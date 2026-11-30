#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核实：整数如何拖累小数的 EDC？

假设 H2：`has()` 里的百分比换算（×100 / ÷100）让 1dp/2dp 的 a 能被整数 b 解释。
  例：a = 50.0（1dp）→ scale=0.01 → target = 5000 → 池里整数 5000 命中。

若是，则 no-int 时 1dp 的 EDC 上升，因为整数不再能"跨尺度"解释它们。

核实方法：对每个 1dp/2dp token，记录「最小改动 a+step」是通过哪个 scale 命中的。
"""
import bisect
import io
import json
import os
import sys
from collections import Counter

M = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(M, "02-方法", "核"))
import numeric_trace as V

TEX = os.path.join(M, "03-样本", "被审计报告", "paper.tex")
t = io.open(TEX, encoding="utf-8").read()
cand = V.extract_numbers(t)
pool_all = V.collect_output_numbers(
    V.load_outputs(os.path.join(M, "03-样本", "被审计报告")))
EPS = 1e-12


def which_scale(arr, x):
    """x 由哪个 scale 命中？返回 (scale, matched_b) 或 (None, None)"""
    for scale in (1.0, 100.0, 0.01):
        tgt = x / scale
        i = bisect.bisect_left(arr, tgt)
        for j in (i - 1, i, i + 1):
            if 0 <= j < len(arr) and abs(arr[j] - tgt) <= EPS:
                return scale, arr[j]
    return None, None


arr_all = sorted(pool_all)
arr_noint = sorted([b for b in pool_all if abs(b - round(b)) > EPS])

tokens = []
for tok, _l in cand:
    try:
        d = V._written_decimals(tok)
        tokens.append((float(tok), d, tok))
    except ValueError:
        continue

print("=" * 78)
print("核实 H2：1dp/2dp 的最小改动是被哪个 scale 命中的？")
print("=" * 78)
print("  scale=1.0  表示同尺度命中（真·邻近值）")
print("  scale=100  表示 a = b×100（a 是百分比读数，b 是比率）")
print("  scale=0.01 表示 a = b÷100（a 是比率，b 是百分比读数）")
print()
print("  形态    命中 scale 分布（最小改动 a+step）")
print("  " + "-" * 62)
detail = {}
for k in ("1dp", "2dp"):
    for a, d, tok in [x for x in tokens if
                      ("%ddp" % x[1]) == k]:
        step = 10 ** (-d)
        pert = a + step
        sc, mb = which_scale(arr_all, pert)
        detail.setdefault(k, []).append((tok, a, step, sc, mb))

for k in ("1dp", "2dp"):
    rs = detail.get(k, [])
    if not rs:
        continue
    c = Counter(r[3] for r in rs)
    print("  %-6s  %s" % (k, dict(c)))

print()
print("=" * 78)
print("样例：由 scale≠1 命中的（这证明整数在跨尺度解释小数）")
print("=" * 78)
shown = 0
for k in ("1dp", "2dp"):
    for tok, a, step, sc, mb in detail.get(k, []):
        if sc is not None and sc != 1.0 and shown < 12:
            print("    a=%-10s step=%-8g scale=%-6s 命中 b=%s"
                  % (tok, step, sc, mb))
            print("        → %g = %g × %g ？ %s"
                  % (a + step, mb, sc, abs(mb * sc - (a + step)) <= EPS))
            shown += 1

print()
print("=" * 78)
print("验证：把百分比换算关掉，no-int 的优势还在吗？")
print("=" * 78)


def edc_strict(pool, toks, allow_scale):
    arr = sorted(pool)
    disc = 0
    for a, d, _tok in toks:
        def has(x):
            scales = (1.0, 100.0, 0.01) if allow_scale else (1.0,)
            for sc in scales:
                tgt = x / sc
                i = bisect.bisect_left(arr, tgt)
                for j in (i - 1, i, i + 1):
                    if 0 <= j < len(arr) and abs(arr[j] - tgt) <= EPS:
                        return True
            return False
        if not has(a):
            continue
        step = 1.0 if d == 0 else 10 ** (-d)
        if not has(a + step) and not has(a - step):
            disc += 1
    return disc / len(toks) if toks else 0.0


for allow in (True, False):
    tag = "含百分比换算" if allow else "**关掉百分比换算**"
    e_full = edc_strict(pool_all, tokens, allow)
    e_noint = edc_strict([b for b in pool_all if abs(b - round(b)) > EPS],
                         tokens, allow)
    print("  %-20s full %.1f%%   no-int %.1f%%   差 %+.1fpp"
          % (tag, 100 * e_full, 100 * e_noint,
             100 * (e_noint - e_full)))

print()
print("  ⇒ 若关掉换算后两者接近，则「整数拖累小数」**完全由百分比换算造成**，")
print("     而不是「整数本身在池里」。这是一个更强也更精确的结论。")

json.dump(dict(
    scale_hits={k: dict(Counter(r[3] for r in v)) for k, v in detail.items()},
    edc_with_scale=dict(
        full=round(edc_strict(pool_all, tokens, True), 4),
        noint=round(edc_strict([b for b in pool_all
                                if abs(b - round(b)) > EPS], tokens, True), 4)),
    edc_no_scale=dict(
        full=round(edc_strict(pool_all, tokens, False), 4),
        noint=round(edc_strict([b for b in pool_all
                                if abs(b - round(b)) > EPS], tokens, False), 4)),
), io.open(os.path.join(M, "04-证据", "主结果", "scale_effect.json"), "w",
           encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print()
print("已写 out/scale_effect.json")
