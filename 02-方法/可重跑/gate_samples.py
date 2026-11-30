#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gate_samples.py — 为 gate 的判据造「构造缺陷样本」并做变异敏感测试。

为什么必须做变异：
    AGENTS.md「围栏有效性的举证要求」写明，报「拦住 N/M」证明不了任何事。
    唯一站得住的验证是变异测试：把判据改成「永远 PASS」，样本必须从
    「抓住」变成「漏掉」。只跑一遍看见报错的样本是假测试。

做法：
    1. 建一个临时目录，写一份**故意违规**的 paper.tex（或缺失 paper.pdf）
    2. 调**真的** gate.chk_xxx()，断言 status == 期望
    3. 把该判据替换为「永远 PASS」，重跑，断言 status 变了（漏检）
    4. 恢复判据

铁律：构造缺陷 + 调用真围栏。两条缺一，样本无效。
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import os
import shutil
import sys
import tempfile

ARCH = _root()
# AUDITEE-OPTIONAL：这个脚本要 import **被审计系统**的 `gate` 模块。
#   那个模块属于另一个项目（model1-arch），不在本仓库里。
#   找不到时**明确跳过**（exit 2），不假装通过 —— 一个「跳过」比一个假的「通过」诚实。
_CANDIDATES = [
    os.environ.get("AUDITEE_ROOT") or "",
    os.path.join(_root(), "..", "model1-arch"),
    os.path.join(_root(), "..", "..", "default-workspace", "model1-arch"),
    # 作者机器上的路径已删除：发布包里不该出现任何人的家目录。
    # 需要它的人设 AUDITEE_ROOT；找不到就 SKIP（见下面的 _require_auditee）。
]
_PROJ = next((c for c in _CANDIDATES
              if c and os.path.isfile(os.path.join(c, "gate.py"))), None)
if _PROJ:
    sys.path.insert(0, _PROJ)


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

try:
    import gate  # noqa: E402
except ImportError:
    print("")
    print("SKIP: gate_samples 需要被审计系统的 gate 模块。")
    print("      设 AUDITEE_ROOT 指向那个项目，或把 gate.py 放进本目录。")
    print("      其余六个脚本不受影响。")
    raise SystemExit(2)


def _write(d, name, text, enc="utf-8"):
    p = os.path.join(d, name)
    io.open(p, "w", encoding=enc, newline="\n").write(text)
    return p


# ── 六个样本的构造器 ──────────────────────────────────────────────────────
def build_bare_pct(d):
    """裸 %：一行里出现未转义的 %，它会把后面变成注释。"""
    _write(d, "paper.tex",
           "\\section{Results}\n"
           "The yield improved by 30% over the baseline.\n")


def build_refs(d):
    """全文 0 条 \\cite —— 后来补的第二半，0 条引用应判 FAIL。"""
    _write(d, "paper.tex",
           "\\section{Introduction}\n"
           "We study the problem. See Figure~\\ref{fig:a}.\n"
           "\\begin{figure}\\label{fig:a}\\end{figure}\n")


def build_causal(d):
    """断言因果但不给设计：claim_words 命中，design 词一个都没有。"""
    _write(d, "paper.tex",
           "\\section{Discussion}\n"
           "Our analysis proves that the treatment causes the outcome. "
           "The point estimate is 1.42 and the two groups differ clearly.\n")


def build_cross(d):
    """跨段一致：两句实词高度相似、数字却不同（83.5% vs 83.4%）。"""
    filler = ("We now describe the dataset preparation steps in order. "
              "The corpus contains thirty documents collected externally. "
              "Each document is parsed into sentences and tables. "
              "Numbers are extracted with a regular expression. "
              "Tokens matching metadata patterns are skipped entirely. ")
    _write(d, "paper.tex",
           "\\section{Results}\n"
           "The tracing rate of numeric tokens in the whole corpus is "
           "83.5 percent for the baseline configuration.\n"
           + filler +
           "\\section{Discussion}\n"
           "The tracing rate of numeric tokens in the whole corpus is "
           "83.4 percent for the baseline configuration.\n")


def build_pdf(d):
    """没有 paper.pdf —— 硬门，只有 tex 不算出稿。"""
    _write(d, "paper.tex", "\\section{X}\nx\n")
    # 故意不写 paper.pdf


def build_aitaste(d):
    """AI 味：同一模板句式反复出现，抬高 score。"""
    body = "\\section{Analysis}\n"
    for i in range(1, 7):
        body += ("针对问题%d，我们首先建立模型，然后求解，接着分析结果，"
                 "最后得出结论并讨论其意义。\n" % i)
    _write(d, "paper.tex", body)


def build_sensitivity(d):
    """敏感性分析三件套全缺：没有 word、没有范围、没有扰动后的判断。"""
    _write(d, "paper.tex",
           "\\section{Results}\n"
           "We fit a linear model and report the coefficient.\n"
           "The estimate is 1.42 on the full sample.\n")

def build_significance(d):
    """只给平凡区间 [0,1]（份额的定义域），不是区间估计。"""
    _write(d, "paper.tex",
           "\\section{Results}\n"
           "The confidence interval for the traced share is [0,1].\n"
           "We report this interval for completeness.\n")

def build_claims(d):
    """缺「声明-证据」整节。"""
    _write(d, "paper.tex",
           "\\section{Results}\n"
           "The measured value is 3 and it is supported.\n")

# ── 样本表：(判据 id, 函数名, 构造器, 期望状态集, 说明) ────────────────────
SAMPLES = [
    ("bare_pct",  "chk_bare_pct",     build_bare_pct, {"FAIL"},
     "裸 % 未转义"),
    ("refs",      "chk_refs",         build_refs,     {"FAIL"},
     "全文 0 条 \\cite"),
    ("causal",    "chk_causal",       build_causal,   {"FAIL", "WARN"},
     "断言因果但不给设计"),
    ("cross",     "chk_cross_section", build_cross,   {"WARN", "FAIL"},
     "同结论数字不同（83.5 vs 83.4）"),
    ("pdf",       "chk_pdf",          build_pdf,      {"FAIL"},
     "没有 paper.pdf"),
    ("ai_taste",  "chk_aitaste",      build_aitaste,  {"WARN", "FAIL"},
     "模板句式反复，抬高 AI 味"),
    ("sensitivity", "chk_sensitivity", build_sensitivity, {"WARN", "FAIL"},
     "敏感性分析三件套全缺"),
    ("significance", "chk_significance", build_significance, {"WARN", "FAIL"},
     "只给平凡区间 [0,1]"),
    ("claims",     "chk_claims",      build_claims,   {"FAIL"},
     "缺「声明-证据」整节"),
]


def run_one(cid, fname, builder, expect):
    """跑一项：构造 → 真判据 → 断言 → 变异 → 断言漏检 → 恢复。"""
    tmp = tempfile.mkdtemp(prefix="gatesample_")
    try:
        builder(tmp)
        real = getattr(gate, fname)

        # ① 真判据必须抓住
        r1 = real(tmp)
        got1 = r1.get("status")
        caught = got1 in expect

        # ② 变异：判据改成「永远 PASS」
        tier = r1.get("tier", gate.SOFT)
        setattr(gate, fname,
                lambda _d, _c=cid, _t=tier: gate._r(_c, _t, "PASS", "MUTATED"))
        try:
            r2 = getattr(gate, fname)(tmp)
            got2 = r2.get("status")
            missed = got2 not in expect          # 变异后应"漏掉"
        finally:
            setattr(gate, fname, real)           # 一定恢复

        ok = caught and missed
        return dict(cid=cid, expect="/".join(sorted(expect)),
                    real=got1, detail=str(r1.get("detail", ""))[:58],
                    mutated=got2, caught=caught, missed=missed, ok=ok)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    rows = []
    for cid, fname, builder, expect, _desc in SAMPLES:
        try:
            rows.append(run_one(cid, fname, builder, expect))
        except Exception as e:                    # noqa: BLE001
            rows.append(dict(cid=cid, expect="/".join(sorted(expect)),
                             real="ERROR", detail=repr(e)[:58],
                             mutated="-", caught=False, missed=False, ok=False))

    print("%-11s %-10s %-9s %-9s %-6s %-6s %s" %
          ("判据", "期望", "真判据", "变异后", "抓住", "漏检", "结果"))
    print("-" * 96)
    for r in rows:
        print("%-11s %-10s %-9s %-9s %-6s %-6s %s   %s" %
              (r["cid"], r["expect"], r["real"], r["mutated"],
               "Y" if r["caught"] else "N",
               "Y" if r["missed"] else "N",
               "PASS" if r["ok"] else "FAIL",
               r["detail"]))

    if "--json" in sys.argv:
        import json as _j
        out = os.path.join(ARCH, r"04-证据\主结果\gate_samples.json")
        _j.dump(dict(
            generated_by="00-读我/gate_samples.py",
            method="construct-defect + call-real-fence + mutation-sensitivity",
            note="每项须同时满足：真判据抓住 + 判据改成永远PASS后漏掉。缺一即假测试。",
            n_samples=len(rows),
            n_valid=sum(1 for r in rows if r["ok"]),
            rows=rows,
        ), io.open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("[json] " + out)

    ok_n = sum(1 for r in rows if r["ok"])
    print("-" * 96)
    print("样本 %d 项 · 有效 %d · 无效 %d" % (len(rows), ok_n, len(rows) - ok_n))
    if ok_n != len(rows):
        print()
        print("无效样本（缺『抓住』或缺『漏检』——都是假测试）：")
        for r in rows:
            if not r["ok"]:
                print("  - %s  真判据=%s 变异后=%s 抓住=%s 漏检=%s"
                      % (r["cid"], r["real"], r["mutated"], r["caught"], r["missed"]))
        return 1
    print()
    print("全部有效：每个样本都被真判据抓住，且判据被改成永远通过后漏掉。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
