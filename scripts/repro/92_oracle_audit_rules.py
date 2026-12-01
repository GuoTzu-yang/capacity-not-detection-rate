#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""92_oracle_audit_rules —— 实验 2（并行路径）：全量规则审计（v2，区间判定版）。

v1 的致命错误
-------------
v1 用「token 前后 45 字符窗口里有没有模式」判定，于是
`Section~\\ref{...}: 5690 tokens` 里的 `5690` 被算成「落在 \\ref 里」——
它其实在花括号**外面**。内部 16 处命中里至少 8 处是这种假阳性。

判据写法改了
------------
不再看窗口，改看**位置**：
  A. 结构区间：先算出 `\\ref{...}` / `\\vspace{...}` / `\\multicolumn{...}` 等的
     [start,end) 区间，token 落在这区间内才算命中。
  B. 赋值参数：token 左侧**紧邻**（只允许空白）是一个 `key =`，且 key 在白名单里。
  C. 后缀单位：token 右侧**紧邻**是 `\\linewidth` / `\\textwidth` / `\\hsize`。

它给出的不是 precision，而是 **precision 的上界**：
    若「任何语境下都不主张」的 token 占 r，则 precision ≤ 1 − r。
"""
from __future__ import annotations

import json
import os
import re
import sys

ARCH = _root()
sys.path.insert(0, os.path.join(ARCH, "02-方法", "核"))
import numeric_trace as V          # noqa: E402
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of

INTERNAL = os.path.join(ARCH, "03-样本", "被审计报告", "paper.tex")
CORPUS = _dir_of('corpus')
OUT = os.path.join(ARCH, "04-证据", "oracle")
NUM = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")

# A. 结构区间：花括号内的数字一律不是主张
STRUCT = re.compile(
    r"\\(?:label|ref|eqref|autoref|cref|Cref|cite|citep|citet|includegraphics|"
    r"vspace|hspace|vskip|hskip|setlength|addtolength|setcounter|addtocounter|"
    r"multirow|multicolumn|scalebox|resizebox|rule|parbox|raisebox|"
    r"fontsize|linespread|arrayrulewidth|tabcolsep|arraystretch|"
    r"hhline|cline|cmidrule|setstretch|hfill|hfil)\*?\s*(?:\[[^\]]*\])?\s*\{[^{}]*\}")

# B. 赋值参数（token 紧跟在 `key =` 之后）
ASSIGN_KEY = re.compile(r"([A-Za-z]+(?:\s+[A-Za-z]+)?)\s*=\s*$")
ASSIGN_WHITELIST = {
    "xmin", "xmax", "ymin", "ymax", "zmin", "zmax", "width", "height", "domain",
    "samples", "scale", "opacity", "rotate", "shift", "anchor", "inner sep",
    "outer sep", "minimum width", "minimum height", "xtick", "ytick", "tick",
    "left", "right", "top", "bottom", "margin", "font", "x", "y", "z",
    "linewidth", "textwidth", "columnwidth", "l", "c", "r",
}

# C. 后缀单位
SUFFIX_UNIT = re.compile(r"^\s*(?:\\linewidth|\\textwidth|\\columnwidth|\\hsize|"
                         r"\\textheight|\\baselineskip|cm|mm|pt|em|ex|bp)\b")


def struct_spans(tex):
    return [(m.start(), m.end()) for m in STRUCT.finditer(tex)]


def in_spans(pos, spans):
    lo, hi = 0, len(spans) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        s, e = spans[mid]
        if pos < s:
            hi = mid - 1
        elif pos >= e:
            lo = mid + 1
        else:
            return True
    return False


def build_line_index(tex):
    """前缀 → [(行起始偏移, 整行)]。用于把 extract_numbers 的片段还原成整行与位置。"""
    idx = {}
    off = 0
    for l in tex.splitlines():
        s = l.strip()
        if s:
            idx.setdefault(s[:40], []).append(off)
        off += len(l) + 1
    return idx


def classify(tex, spans, idx, tok, prefix):
    p = (prefix or "").strip()
    offs = idx.get(p[:40], [])
    best = None
    for off in offs:
        end = tex.find("\n", off)
        line = tex[off:end if end >= 0 else len(tex)]
        pos = line.find(tok)
        if pos >= 0:
            best = (off, line, pos)
            break
    if best is None:
        return None, ""
    off, line, pos = best
    gpos = off + pos
    if in_spans(gpos, spans):
        return "结构区间内", line[max(0, pos - 40):pos + len(tok) + 40].strip()
    before = line[:pos]
    m = ASSIGN_KEY.search(before)
    if m and m.group(1).strip() in ASSIGN_WHITELIST:
        return "赋值参数", line[max(0, pos - 40):pos + len(tok) + 40].strip()
    after = line[pos + len(tok):]
    if SUFFIX_UNIT.match(after):
        return "后缀单位", line[max(0, pos - 40):pos + len(tok) + 40].strip()
    return None, ""


def audit(tex, label, want_samples=0):
    spans = struct_spans(tex)
    idx = build_line_index(tex)
    cand = V.extract_numbers(tex)
    n = len(cand)
    flags, samples = {}, []
    for tok, prefix in cand:
        why, win = classify(tex, spans, idx, tok, prefix)
        if why:
            flags[why] = flags.get(why, 0) + 1
            if len(samples) < max(want_samples, 12):
                samples.append(dict(paper=label, tok=tok, why=why, window=win[:150]))
    return n, flags, samples


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    print("=" * 92)
    print("全量规则审计 v2（区间判定）：找「任何语境下都不主张」的 token")
    print("=" * 92)

    tex = open(INTERNAL, encoding="utf-8", errors="replace").read()
    n_i, f_i, s_i = audit(tex, "内部/paper.tex", 40)
    tot_i = sum(f_i.values())
    print()
    print("内部/paper.tex：N=%d  疑似非主张 %d (%.2f%%)  ⇒ precision 上界 %.4f"
          % (n_i, tot_i, 100.0 * tot_i / n_i, 1 - tot_i / n_i))
    for k, v in sorted(f_i.items(), key=lambda x: -x[1]):
        print("    %-12s %3d" % (k, v))
    if s_i:
        print("  样例：")
        for x in s_i[:6]:
            print("    [%s] %r …%s…" % (x["why"], x["tok"], x["window"][:100]))

    n_e, f_e = 0, {}
    all_s = []
    per = []
    print()
    print("%-14s %-8s %-6s %s" % ("paper", "N", "疑似", "比例"))
    for p in sorted(os.listdir(CORPUS)):
        root = os.path.join(CORPUS, p)
        if not os.path.isdir(root):
            continue
        files = [os.path.join(r, f) for r, _d, fs in os.walk(root)
                 for f in sorted(fs) if f.endswith(".tex")]
        if not files:
            continue
        best, bestn = None, 0
        for x in files:
            nn = len(V.extract_numbers(open(x, encoding="utf-8", errors="replace").read()))
            if nn > bestn:
                best, bestn = x, nn
        if best is None or bestn < 40:
            continue
        t = open(best, encoding="utf-8", errors="replace").read()
        n, f, s = audit(t, p)
        n_e += n
        for k, v in f.items():
            f_e[k] = f_e.get(k, 0) + v
        tot = sum(f.values())
        per.append(dict(paper=p, N=n, flagged=tot, by_why=f,
                        ratio=round(tot / n, 4) if n else 0))
        if tot:
            print("%-14s %-8d %-6d %.1f%%" % (p, n, tot, 100.0 * tot / n), flush=True)
        all_s.extend(s)

    tot_e = sum(f_e.values())
    print()
    print("外部合计：N=%d  疑似非主张 %d (%.3f%%)  ⇒ precision 上界 %.4f"
          % (n_e, tot_e, 100.0 * tot_e / n_e, 1 - tot_e / n_e))
    for k, v in sorted(f_e.items(), key=lambda x: -x[1]):
        print("    %-12s %6d" % (k, v))

    print()
    print("=" * 92)
    print("判据")
    print("=" * 92)
    verdict = {}
    for label, tot, n in (("内部", tot_i, n_i), ("外部", tot_e, n_e)):
        ub = 1 - tot / n if n else 1.0
        v = "**< 0.95 ⇒ 规则必须修**" if ub < 0.95 else "≥ 0.95，需人工确认"
        verdict[label] = dict(precision_upper_bound=round(ub, 4), flagged=tot, n=n)
        print("  %s precision 上界 %.4f  %s" % (label, ub, v))

    json.dump({"internal": {**verdict.get("内部", {}), "by_why": f_i},
               "external": {**verdict.get("外部", {}), "by_why": f_e, "per_paper": per},
               "samples": all_s[:400],
               "method": "span/adjacency based; window matching removed (v1 false positives)"},
              open(os.path.join(OUT, "规则审计.json"), "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=1)
    print()
    print("已写", os.path.join(OUT, "规则审计.json"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
