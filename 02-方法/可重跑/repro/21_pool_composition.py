#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P1 修正版：EDC 作为「池组成」的函数（真实剂量-反应，非构造必然）

为什么换设计：
  原设计 L0（全池）→ L3（字段级绑定）是构造必然——
  字段级绑定下任何改动都不通过 ⇒ EDC 必然 100%，那不是发现。

本设计测的是**池的实际组成**如何影响 EDC：
  · 全池 8342（含 827 个整数）
  · 删掉所有整数（只留小数）
  · 只留 1e2 段整数
  · 池随机缩到 100 / 300 / 1000
每一档都不是定义，都是可观测的池属性。

判据：EDC 是否随「整数格点密度」单调下降。
"""
import bisect
import io
import json
import os
import random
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


def make_hasher(pool):
    arr = sorted(pool)

    def has(x):
        for scale in (1.0, 100.0, 0.01):
            tgt = x / scale
            i = bisect.bisect_left(arr, tgt)
            for j in (i - 1, i, i + 1):
                if 0 <= j < len(arr) and abs(arr[j] - tgt) <= EPS:
                    return True
        return False
    return has


def edc(pool, tokens):
    has = make_hasher(pool)
    disc = pres = 0
    for a, d in tokens:
        if not has(a):
            continue
        pres += 1
        step = 1.0 if d == 0 else 10 ** (-d)
        if not has(a + step) and not has(a - step):
            disc += 1
    return pres, disc, (disc / len(tokens) if tokens else 0.0)


tokens = []
for tok, _l in cand:
    try:
        tokens.append((float(tok), V._written_decimals(tok)))
    except ValueError:
        continue

# 池的几种组成
int_pool = [b for b in pool_all if abs(b - round(b)) <= EPS]
dec_pool = [b for b in pool_all if abs(b - round(b)) > EPS]
b1e2 = [b for b in pool_all
        if 100 <= abs(b) < 1000 and abs(b - round(b)) <= EPS]
b1e3 = [b for b in pool_all
        if 1000 <= abs(b) < 10000 and abs(b - round(b)) <= EPS]

VARIANTS = [
    ("full（8342）", pool_all),
    ("no-int（只留小数）", dec_pool),
    ("only-1e2-int", b1e2),
    ("only-1e3-int", b1e3),
]

print("=" * 78)
print("池的组成")
print("=" * 78)
for nm, p in VARIANTS:
    ni = sum(1 for b in p if abs(b - round(b)) <= EPS)
    print("  %-22s %5d 个数，其中整数 %5d" % (nm, len(p), ni))
print()

print("=" * 78)
print("EDC 作为池组成的函数（N=%d）" % len(tokens))
print("=" * 78)
print("  池                     present   disc    EDC")
print("  " + "-" * 56)
rows = []
for nm, p in VARIANTS:
    pres, disc, r = edc(p, tokens)
    rows.append(dict(pool=nm, n_pool=len(p), present=pres, disc=disc, edc=r))
    print("  %-22s %7d  %5d  %5.1f%%" % (nm, pres, disc, 100 * r))

print()
print("=" * 78)
print("池大小梯度（随机抽样，每档 20 次取均值）")
print("=" * 78)
random.seed(20261129)
print("  m        EDC 均值    [2.5%, 97.5%]")
print("  " + "-" * 46)
curve = []
for m in (30, 100, 300, 1000, 3000, len(pool_all)):
    rs = []
    for _ in range(20):
        sub = random.sample(pool_all, min(m, len(pool_all)))
        _p, _d, r = edc(sub, tokens)
        rs.append(r)
    rs.sort()
    avg = sum(rs) / len(rs)
    lo, hi = rs[int(0.025 * len(rs))], rs[min(len(rs) - 1, int(0.975 * len(rs)))]
    curve.append(dict(m=m, mean=round(avg, 4), ci=[round(lo, 4), round(hi, 4)]))
    print("  %-7d  %9.4f    [%.3f, %.3f]" % (m, avg, lo, hi))

print()
print("=" * 78)
print("按形态分层 × 池组成（关键表）")
print("=" * 78)
byc = {}
for a, d in tokens:
    k = ("int" if d == 0 else ("1dp" if d == 1 else
                              ("2dp" if d == 2 else ">=3dp")))
    byc.setdefault(k, []).append((a, d))
print("  池                  int      1dp      2dp      >=3dp")
print("  " + "-" * 62)
for nm, p in VARIANTS:
    cells = []
    for k in ("int", "1dp", "2dp", ">=3dp"):
        _pr, _ds, r = edc(p, byc.get(k, []))
        cells.append("%5.1f%%" % (100 * r))
    print("  %-20s %s" % (nm, "  ".join(cells)))

print()
print("=" * 78)
print("判读")
print("=" * 78)
full = next(r for r in rows if r["pool"].startswith("full"))
noint = next(r for r in rows if r["pool"].startswith("no-int"))
print("  full（含 827 整数）        EDC = %.1f%%" % (100 * full["edc"]))
print("  no-int（删掉所有整数）     EDC = %.1f%%" % (100 * noint["edc"]))
print("  差：%+.1f 个百分点" % (100 * (noint["edc"] - full["edc"])))
print()
print("  ⇒ 若 no-int 显著高于 full，说明**整数在池里是 EDC 的主要拖累**。")
print("  ⇒ 这是池组成的真实效应，不是定义。")

json.dump(dict(n_tokens=len(tokens),
               variants=rows, curve=curve,
               by_class={k: len(v) for k, v in byc.items()}),
          io.open(os.path.join(M, "04-证据", "主结果", "pool_composition.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/pool_composition.json")
