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
PROJ = os.environ.get("AUDITEE_ROOT", r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch")
CORPUS = _dir_of('corpus')
sys.path.insert(0, PROJ)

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
        for cand in (name, name + ".tex"):
            p = os.path.join(root, cand)
            if os.path.exists(p):
                return flatten(p, root, depth + 1, seen)
            # 相对当前文件所在目录
            p2 = os.path.join(os.path.dirname(path), cand)
            if os.path.exists(p2):
                return flatten(p2, root, depth + 1, seen)
        return ""                                        # 展不开就置空

    return INPUT_RE.sub(repl, txt)


def main():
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
        merged = flatten(main_tex, root)
        tmp = tempfile.mkdtemp(prefix="ext_")
        try:
            io.open(os.path.join(tmp, "paper.tex"), "w",
                    encoding="utf-8", newline="\n").write(merged)
            row = dict(paper=name, main_tex=os.path.basename(main_tex),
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
    out = dict(generated_by="02-方法/可重跑/external_corpus_judge.py",
               corpus=CORPUS, n_papers=len(per_paper),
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

    o = os.path.join(_dir_of('evidence'), "external_corpus_judge.json")
    json.dump(out, io.open(o, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print()
    print("[json] " + o)
    return 0


if __name__ == "__main__":
    sys.exit(main())
