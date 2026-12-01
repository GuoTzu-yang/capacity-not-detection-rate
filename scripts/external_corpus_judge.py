#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""external_corpus_judge.py — 第二验证域：在外部语料上跑「只看 tex」的判据。

为什么不能直接跑 J4/J5/J8（判据 ④ 的结构性限制）：
    J4 要 kind + source、J5 要结果目录池、J8 要 generated_from + 脚本指纹。
    外部 arXiv 论文**没有生成流水线**，这三样在结构上不存在。
    ⇒ 第二域只能跑「只读 tex 就能判」的那一族。

本脚本做的：
    1. 为每篇外部论文合并 tex（递归展开 \\input / \\include）
    2. 写成临时目录里的 paper.tex
    3. 逐项调用 gate 里**只读 tex** 的判据
    4. 统计每一项在这批语料上的**失效率**（FAIL+WARN / 可判定的篇数）

用法：
    python external_corpus_judge.py            # 全部
    python external_corpus_judge.py --limit 3  # 只跑前 3 篇（试跑）
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import json
import os
import re
import shutil
import sys
import tempfile

ARCH = _root()
PROJ = os.environ.get("AUDITEE_ROOT", "")
CORPUS = _dir_of('corpus')
sys.path.insert(0, PROJ)


# AUDITEE-GUARD：被审计系统的模块不在本仓库里。读不到它不是论文的问题，
# 是「这台机器上没有那个项目」。所以给 SKIP（exit 2），不给 FAIL。
# 为什么放在这里而不是包住每个 import：预检过了，下面的 import 必然也过；
# 而 outcome_family_inject.py 的三个 import 分散在三个函数里，逐个包会更乱。
def _require_auditee(*mods):
    missing = []
    for m in mods:
        try:
            __import__(m)
        except ModuleNotFoundError:
            missing.append(m)
    if missing:
        print("SKIP: needs the audited system's modules (%s), which are not in this "
              "repository." % ", ".join(missing))
        print("      Set AUDITEE_ROOT to a checkout of that project, or ignore this "
              "check: it verifies the audited system, not this paper.")
        raise SystemExit(2)

_require_auditee("gate")

import gate  # noqa: E402

LIMIT = None
if "--limit" in sys.argv:
    LIMIT = int(sys.argv[sys.argv.index("--limit") + 1])

# 只读 tex 的判据（不需要 data / 结果池 / 生成来源）
TEX_ONLY = [
    ("bare_pct",     lambda d: gate.chk_bare_pct(d)),
    ("refs",         lambda d: gate.chk_refs(d)),
    ("causal",       lambda d: gate.chk_causal(d)),
    ("cross",        lambda d: gate.chk_cross_section(d)),
    ("sensitivity",  lambda d: gate.chk_sensitivity(d)),
    ("significance", lambda d: gate.chk_significance(d)),
    ("claims",       lambda d: gate.chk_claims(d)),
    ("ai_taste",     lambda d: gate.chk_aitaste(d)),
    ("abstract",     lambda d: gate.chk_abstract(d)),
    ("rigor",        lambda d: gate.chk_rigor(d)),
    ("required",     lambda d: gate.chk_required(d)),
    ("innovation",   lambda d: gate.chk_innovation(d)),
]

def atomic_write_json(obj, path):
    """原子写：先写同目录 .tmp，再 os.replace 覆盖。

    为什么：原来是 json.dump(v, open(path,"w")) —— 直接开目标文件写。
    实测（R5）在 8.7 秒的脚本上四个时点 kill 都没抓到撕裂写，因为
    写入窗口只有几十毫秒。但「没抓到」不等于「不可能」：如果写到一半
    被杀，会留下一个**存在但不可解析**的文件 —— 缺失可被检测，
    半截会引发静默污染。所以改成原子写，把这个理论窗口彻底关掉。

    用 os.replace 而不是 os.rename：前者在 POSIX 和 Windows 上都能
    原子地覆盖已存在的目标。
    """
    tmp = path + ".tmp"
    with io.open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


UNRESOLVED = []          # 每次 flatten 前清空；记录所有展不开的 \\input
INPUT_RE = re.compile(r"\\(?:input|include)\{([^}]+)\}")
DOC_RE = re.compile(r"\\documentclass")


def pick_main_tex(root):
    """找主 tex：含 \\documentclass 的那个；找不到就取最大的 .tex。"""
    cands, texs = [], []
    for dirpath, _dn, fns in os.walk(root):
        for fn in fns:
            if not fn.lower().endswith(".tex"):
                continue
            p = os.path.join(dirpath, fn)
            texs.append(p)
            try:
                head = io.open(p, encoding="utf-8", errors="ignore").read(20000)
            except Exception:                            # noqa: BLE001
                continue
            if DOC_RE.search(head):
                cands.append(p)
    if cands:
        # ★ 原来是 cands[0]，而 cands 来自 os.walk —— 顺序不定。
        # 2112.12870 自带两份 ais.tex（根目录 + 一个副本子目录），
        # 读哪份看运气。改成：优先路径层数最浅的，同层按路径字典序。
        cands.sort(key=lambda p: (p.count(os.sep) - root.count(os.sep), p))
        return cands[0]
    return max(texs, key=lambda p: os.path.getsize(p)) if texs else None


def flatten(path, root, depth=0, seen=None):
    """递归展开 \\input / \\include，返回合并后的文本。"""
    if seen is None:
        seen = set()
    if depth > 8 or path in seen or not os.path.exists(path):
        return ""
    seen.add(path)
    try:
        txt = io.open(path, encoding="utf-8", errors="ignore").read()
    except Exception:                                    # noqa: BLE001
        return ""

    def repl(m):
        name = m.group(1).strip()
        # 原来是「展不开就 return ""」，不报错、不计数、不记录。
        # 于是一个缺失的文件变成一个缺失的章节，静默地。
        # 实测 34 篇里 9 篇有未解析 input，2 篇丢了正文散文本身。
        # 现在：把未解析路径记进 UNRESOLVED，并把 \input{...} 原样留在
        # 输出里 —— 下游判据和人都能看见「这里少了一块」。
        for cand in (name, name + ".tex"):
            for base in (root, os.path.dirname(path)):
                pp = os.path.join(base, cand)
                if os.path.exists(pp):
                    return flatten(pp, root, depth + 1, seen)
        # ★ SUBTREE_FALLBACK：还找不到，就在整棵树里找 basename。
        # 实测 2611.34539 的 main.tex 在根目录、11 个正文文件全在 drafts/，
        # 而 main.tex 写的是 \input{abstract}（不带路径）——前两个基点都够不着。
        # SUBTREE_ORDERED：原来是裸 os.walk，返回第一个同名文件。
        # 语料里有 52 组跨目录同名 tex（最险的是 2112.12870 自带一份副本），
        # 所以「第一个」取决于文件系统的遍历顺序 —— 本次实测 5 次一致，
        # 但那不是保证，是 NTFS 行为的副作用。
        # 现在显式排序：浅层优先，同层按路径字典序。
        target = os.path.basename(name)
        hits = []
        for dp, _dn, fns in os.walk(root):
            for fn in fns:
                if fn == target or fn == target + ".tex":
                    hits.append(os.path.join(dp, fn))
        if hits:
            hits.sort(key=lambda q: (q.count(os.sep), q))
            return flatten(hits[0], root, depth + 1, seen)
        UNRESOLVED.append(name)
        return "\\input{%s}" % name

    return INPUT_RE.sub(repl, txt)


def main():
    # CORPUS-MISSING：发布树里不带 34 篇语料（第三方版权），_dir_of('corpus') 返回 None。
    #   os.path.isdir(None) 会抛 TypeError，所以先判 None。
    #   返回 2 = 「明确跳过」，由 final_check 识别，不算失败。
    if CORPUS is None:
        print("SKIP: 本仓库不分发外部语料（第三方 arXiv 论文）。")
        print("      把 34 篇按 ID 取回，放在 03-样本/外部语料/ 或设 CORPUS_DIR。")
        print("      ID 清单见 evidence/external_corpus_judge.json -> per_paper[].paper")
        return 2
    if not os.path.isdir(CORPUS):
        print("MISSING corpus: %s" % CORPUS)
        return 2
    papers = sorted(d for d in os.listdir(CORPUS)
                    if os.path.isdir(os.path.join(CORPUS, d)))
    if LIMIT:
        papers = papers[:LIMIT]
    print("语料: %d 篇（%s）" % (len(papers), CORPUS))
    print("判据: %d 项（只读 tex）" % len(TEX_ONLY))
    print()

    per_paper = []
    tally = {cid: dict(total=0, judged=0, fail=0, warn=0, pass_=0, na=0)
             for cid, _ in TEX_ONLY}

    for name in papers:
        root = os.path.join(CORPUS, name)
        main_tex = pick_main_tex(root)
        if not main_tex:
            print("  %-14s 无 tex，跳过" % name)
            continue
        UNRESOLVED.clear()                 # 每篇重置
        merged = flatten(main_tex, root)
        unresolved = list(UNRESOLVED)      # 记下这一篇展不开的 \input
        tmp = tempfile.mkdtemp(prefix="ext_")
        try:
            io.open(os.path.join(tmp, "paper.tex"), "w",
                    encoding="utf-8", newline="\n").write(merged)
            row = dict(paper=name, main_tex=os.path.basename(main_tex),
                   merge_unresolved=unresolved, merge_unresolved_n=len(unresolved),
                       tex_bytes=len(merged.encode("utf-8")), checks={})
            for cid, fn in TEX_ONLY:
                try:
                    r = fn(tmp)
                    st = (r or {}).get("status", "ERR")
                except Exception as e:                   # noqa: BLE001
                    st = "ERR"
                    r = dict(detail=repr(e)[:80])
                t = tally[cid]
                t["total"] += 1
                if st in ("PASS",):
                    t["pass_"] += 1
                    t["judged"] += 1
                elif st == "FAIL":
                    t["fail"] += 1
                    t["judged"] += 1
                elif st == "WARN":
                    t["warn"] += 1
                    t["judged"] += 1
                else:
                    t["na"] += 1
                row["checks"][cid] = dict(status=st,
                                          detail=str((r or {}).get("detail", ""))[:90])
            per_paper.append(row)
            nf = sum(1 for v in row["checks"].values() if v["status"] == "FAIL")
            nw = sum(1 for v in row["checks"].values() if v["status"] == "WARN")
            print("  %-14s %6d B  FAIL %2d  WARN %2d" % (name, row["tex_bytes"], nf, nw))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    print()
    print("=== 各项判据在这批语料上的失效率 ===")
    print("%-14s %6s %7s %6s %6s %7s %s" %
          ("判据", "可判", "FAIL", "WARN", "PASS", "N/A", "失效率(FAIL+WARN)/可判"))
    print("-" * 84)
    # ★ 加顶层汇总：原来「哪些篇有未解析 input」只埋在 per_paper[] 里，
    # 顶层没有、退出码也没有 —— 于是「修了合并器」这件事在链路上仍然是静默的。
    unresolved_papers = [r["paper"] for r in per_paper if r.get("merge_unresolved_n")]
    empty_papers = [r["paper"] for r in per_paper if not r.get("tex_bytes")]

    # ★ verdict：可机读的质量判据。
    #    对抗评审指出，「默认退出 0 + 告警打到 stderr」把「要不要人工介入」
    #    完全交给了人眼和 CI 日志 —— 那和「只写进 json」是同一类静默的变体。
    #    所以除了退出码，再给一个不依赖退出码、不依赖人眼的字段：
    #      ok        = 0 未解析、0 空篇
    #      degraded  = 有未解析或空篇（结果可用，但有已知的截断）
    #    （failed 由退出码表达：跑不起来时根本到不了这里）
    if empty_papers or unresolved_papers:
        verdict = "degraded"
    else:
        verdict = "ok"

    out = dict(generated_by="02-方法/可重跑/external_corpus_judge.py",
               corpus=CORPUS, n_papers=len(per_paper),
               verdict=verdict,
               n_unresolved=len(unresolved_papers),
               unresolved_papers=unresolved_papers,
               n_empty=len(empty_papers),
               empty_papers=empty_papers,
               note="第二验证域：只跑『只读 tex』的判据。J4/J5/J8 在外部语料上"
                    "结构上不可判（无生成来源字段）。",
               per_check={}, per_paper=per_paper)
    for cid, _ in TEX_ONLY:
        t = tally[cid]
        judged = t["judged"]
        bad = t["fail"] + t["warn"]
        rate = (bad / judged) if judged else None
        print("%-14s %6d %7d %6d %6d %7d %s" % (
            cid, judged, t["fail"], t["warn"], t["pass_"], t["na"],
            ("%.1f%%" % (rate * 100)) if rate is not None else "—"))
        out["per_check"][cid] = dict(judged=judged, fail=t["fail"], warn=t["warn"],
                                     pass_=t["pass_"], na=t["na"],
                                     fail_rate=round(rate, 4) if rate is not None else None)

    # ★ 显式告警：这两个数不为 0 时，读者必须看见，不能只在 json 里
    if unresolved_papers:
        print()
        print("!! 有 %d / %d 篇存在未解析的 \\input（正文可能被截断）：" %
              (len(unresolved_papers), len(per_paper)))
        for nm in unresolved_papers:
            row = next(r for r in per_paper if r["paper"] == nm)
            print("     %-14s %d 个: %s" % (nm, row["merge_unresolved_n"],
                                            ", ".join(row["merge_unresolved"][:4])))
        print("   这些篇的判据结果可能被截断影响 —— 见 supplementary-S6")
    if empty_papers:
        print()
        print("!! 有 %d 篇一个 .tex 都没读到（tex_bytes = 0）：%s" %
              (len(empty_papers), ", ".join(empty_papers)))

    o = os.path.join(_dir_of('evidence'), "external_corpus_judge.json")
    atomic_write_json(out, o)
    print()
    print()
    print("[verdict] %s   （ok = 无未解析无空篇；degraded = 结果可用但有已知截断）" % verdict)
    print("[json] " + o)
    # 退出码分级：
    #   0 = 全部读到且无未解析
    #   2 = 有未解析（数据质量问题：正文可能被截断）—— 非零，但不同于崩溃
    #   3 = 有空篇（真失败：一篇论文一个 .tex 都没读到）
    # 默认退出 0：告警已经打印，但「有未解析」是**已知的数据质量状态**，
    # 不是脚本崩溃 —— final_check 靠退出码区分这两者，所以不能一律非零。
    # 需要让 CI 卡住时加 --strict：空篇 3、有未解析 2。
    strict = "--strict" in sys.argv
    if strict:
        if empty_papers:
            return 3
        if unresolved_papers:
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
