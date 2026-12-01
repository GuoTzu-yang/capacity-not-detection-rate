#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""60_controlled_gates —— 反推 tol/strict/exact 三档门的语义（单遍合并版）。

背景（实测）：
  · `controlled_gates.json` 只有 30 个 rate，没有生成脚本、阈值、分母定义。
  · SPEC_v1.2 无 tol/strict/exact 条款，只有「含跨尺度 / 仅同尺度」。
  · `tol` 档在 2611.34427 上是 49 条未溯源，而 `trace` 现状是 48 条 ⇒ tol ≠ trace。

做法：把「门的可能实现」穷举成若干变体，各算 30 篇的 untraced 率，
     与旧 rates **逐篇**比对。哪个变体精确复现哪一档，语义就钉死在哪一档。
     一个都复现不出 ⇒ 旧口径已丢失，论文必须重报（这本身也是可写的结论）。

单遍设计：对每个 token，遍历 pool 一次，同时判定全部变体；
         全部命中即 break。比「每变体各扫一遍」快数倍。
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

ARCH = _root()
sys.path.insert(0, os.path.join(ARCH, "02-方法", "核"))
import numeric_trace as V          # noqa: E402
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of

CORPUS = _dir_of('corpus')
OLD = json.load(open(os.path.join(ARCH, "04-证据", "基准副本",
                                  "controlled_gates.json"), encoding="utf-8"))

NUM = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")


def tabular_numbers(tex):
    out = []
    for m in re.finditer(r"\\begin\{(tabular|array|tabularx|longtable)\*?\}"
                         r"(?:\{[^{}]*\})?(.*?)\\end\{\1\*?\}", tex, re.S):
        for mm in NUM.finditer(m.group(2)):
            try:
                out.append(float(mm.group(0)))
            except ValueError:
                pass
    return out


def collect_tex(root):
    out = []
    for r, _d, fs in os.walk(root):
        for f in sorted(fs):
            if f.endswith(".tex"):
                out.append(os.path.join(r, f))
    return out


# ── 变体：(名字, 判定函数, 位数口径) ──
def n_h0(a, b, dec):
    return V._near(a, b, dec)


def n_h1(a, b, dec):
    if a == b:
        return True
    try:
        return abs(round(b, dec) - a) <= 1e-12
    except (ValueError, OverflowError):
        return False


def n_h3(a, b, dec):
    return a == b


def n_h4(a, b, dec):
    m = max(abs(a), abs(b))
    if m == 0:
        return True
    return abs(a - b) <= 1e-6 * m or abs(a - b * 100) <= 1e-6 * m \
        or abs(a - b * 0.01) <= 1e-6 * m


def n_h5(a, b, dec):
    m = max(abs(a), abs(b))
    if m == 0:
        return True
    return abs(a - b) <= 1e-3 * m or abs(a - b * 100) <= 1e-3 * m \
        or abs(a - b * 0.01) <= 1e-3 * m


SPECS = [
    ("H0_现状", n_h0, "written"),
    ("H1_仅同尺度", n_h1, "written"),
    ("H2_float位数", n_h0, "float"),
    ("H3_精确相等", n_h3, "written"),
    ("H4_rel1e-6", n_h4, "written"),
    ("H5_rel1e-3", n_h5, "written"),
    ("H6_整数float", n_h0, "mix"),      # 整数取 float 位数、小数取书写位数
]
NAMES = [s[0] for s in SPECS]


def pick_dec(tok, v, dm):
    if dm == "written":
        return V._written_decimals(tok)
    if dm == "float":
        return V._decimals(v)
    # mix：整数按 float repr，小数/科学计数按书写形态
    t = str(tok).strip().replace("\u2212", "-").rstrip("%").replace(",", "")
    return V._decimals(v) if ("." not in t and "e" not in t.lower()) \
        else V._written_decimals(tok)


def run_one(tex, pool):
    cand = V.extract_numbers(tex)
    tot = {k: 0 for k in NAMES}
    unt = {k: 0 for k in NAMES}
    for tok, _line in cand:
        try:
            v = float(tok)
        except ValueError:
            continue
        decw = V._written_decimals(tok)
        decf = V._decimals(v)
        decm = pick_dec(tok, v, "mix")
        for k in NAMES:
            tot[k] += 1
        found = dict.fromkeys(NAMES, False)
        for p in pool:
            for name, fn, dm in SPECS:
                if found[name]:
                    continue
                d = decw if dm == "written" else (decf if dm == "float" else decm)
                if fn(v, p, d):
                    found[name] = True
            if all(found.values()):
                break
        for name in NAMES:
            if not found[name]:
                unt[name] += 1
    return {k: (unt[k] / tot[k] if tot[k] else 0.0) for k in NAMES}


def main() -> int:
    print("=" * 78)
    print("0 旧数据摘要（待反推）")
    print("=" * 78)
    for m, d in OLD["modes"].items():
        s = d["stat"]
        print("  %-7s med=%.6f p25=%.6f p75=%.6f mean=%.6f mx=%.6f"
              % (m, s["med"], s["p25"], s["p75"], s["mean"], s["mx"]))
    print("  n_fail=%s  n_fail_halt=%s  ratio_tol_exact=%s"
          % (OLD["n_fail"], OLD["n_fail_halt"], OLD["ratio_tol_exact"]))

    papers = []
    for p in sorted(os.listdir(CORPUS)):
        root = os.path.join(CORPUS, p)
        if not os.path.isdir(root):
            continue
        files = collect_tex(root)
        if not files:
            continue
        allt = "\n".join(open(x, encoding="utf-8", errors="replace").read()
                         for x in files)
        pool = tabular_numbers(allt)
        if len(pool) < 100:
            continue
        best, bestn = None, 0
        for x in files:
            nn = len(V.extract_numbers(
                open(x, encoding="utf-8", errors="replace").read()))
            if nn > bestn:
                best, bestn = x, nn
        if best and bestn >= 40:
            papers.append((p, pool, best))
    print()
    print("候选篇数 = %d（旧数据 n=%d）" % (len(papers), OLD["modes"]["tol"]["stat"]["n"]))
    print()

    rates = {k: [] for k in NAMES}
    t0 = time.time()
    for i, (p, pool, main) in enumerate(papers, 1):
        tex = open(main, encoding="utf-8", errors="replace").read()
        r = run_one(tex, pool)
        for k in NAMES:
            rates[k].append(r[k])
        print("  [%2d/%d] %-14s pool=%-5d %s  (%.1fs)"
              % (i, len(papers), p, len(pool),
                 " ".join("%s=%.4f" % (k.split("_")[0], r[k]) for k in NAMES),
                 time.time() - t0), flush=True)

    print()
    print("=" * 78)
    print("1 各变体 vs 旧三档：逐篇相同位置数 / 30")
    print("=" * 78)
    print("%-14s %-10s %-10s %-10s" % ("变体", "vs tol", "vs strict", "vs exact"))
    best = {}
    for k in NAMES:
        cells, hits = [], []
        for mode in ("tol", "strict", "exact"):
            old = OLD["modes"][mode]["rates"]
            same = sum(1 for a, b in zip(rates[k], old) if abs(a - b) < 1e-9)
            cells.append("%d/30" % same)
            hits.append(same)
        print("%-14s %-10s %-10s %-10s" % (k, cells[0], cells[1], cells[2]))
        top = max(range(3), key=lambda j: hits[j])
        best[k] = ("tol", "strict", "exact")[top], hits[top]

    print()
    print("=" * 78)
    print("2 最可能匹配")
    print("=" * 78)
    for k in NAMES:
        mode, n = best[k]
        print("  %-14s → %-8s 逐篇对上 %d/30" % (k, mode if n else "无", n))

    print()
    print("=" * 78)
    print("3 逐篇明细")
    print("=" * 78)
    print("%-14s %-9s %-9s %-9s" % ("paper", "old_tol", "old_strict", "old_exact")
          + "".join("%-11s" % k.split("_")[0] for k in NAMES))
    for i, (p, _a, _b) in enumerate(papers):
        line = "%-14s %-9.6f %-9.6f %-9.6f" % (
            p, OLD["modes"]["tol"]["rates"][i], OLD["modes"]["strict"]["rates"][i],
            OLD["modes"]["exact"]["rates"][i])
        line += "".join("%-11.6f" % rates[k][i] for k in NAMES)
        print(line)

    out = os.path.join(_dir_of('evidence'), "controlled_gates_recomputed.json")
    json.dump({"papers": [p for p, _a, _b in papers],
               "variants": rates,
               "old": {m: OLD["modes"][m]["rates"] for m in OLD["modes"]},
               "best_match": {k: {"mode": best[k][0], "hits": best[k][1]}
                              for k in NAMES},
               "n_fail_halt": OLD["n_fail_halt"]},
              open(out, "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=1)
    print()
    print("已写", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
