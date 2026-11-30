#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""85_tau_scan —— 阈值扫描 k_need(τ)：回答「为什么是 0.9」。

这是最便宜的那一项 —— 纯 re-analysis，不用新实验。

做什么
------
对 τ 从 0.70 扫到 0.99：
  1. 每篇在这个 τ 下是 PASS 还是 FAIL（判据：base_ratio ≥ τ）
  2. PASS 篇的 k_need = ⌊N(1−τ)⌋ + 1 − base_unt（恒等式，残差已在 12 篇上验过为 0）
  3. 记录 PASS 篇数 / k_need 的中位、min、max

两个关键量
----------
· **陡崖**：PASS 篇数随 τ 的跳变。若 τ=0.90 恰在陡崖上，说明「0.9」这个选择对样本构成高度敏感。
· **τ 的安全上限**：对每篇求「要使 k_need ≥ M（我这里取 M=5，一个"有意义的容量"）所需的最大 τ」：
      ⌊N(1−τ)⌋ + 1 − bu ≥ M  ⇒  τ ≤ 1 − (M − 1 + bu)/N
  取所有 PASS 篇的最小值，就是「保证容量 ≥ M 的 τ 上限」。
  ⇒ 这条直接给出「0.9 该不该调、调到多少」的可执行答案。

注：k_need 对 τ 的斜率是 −N（线性）。所以「陡崖」不在 k_need 本身，而在 **PASS 篇集**。
"""
from __future__ import annotations

import io
import json
import math
import os
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of

ARCH = _root()
P3 = os.path.join(ARCH, "04-证据", "基准副本", "p3_30papers.json")
p3 = json.load(io.open(P3, encoding="utf-8"))
info = p3["paper_info"]
papers = sorted(info)

TAUS = [round(0.70 + 0.005 * i, 3) for i in range(int((0.99 - 0.70) / 0.005) + 1)]


def scan(tau):
    rows = []
    for p in papers:
        N = info[p]["n"]
        bu = info[p]["base_untraced"]
        br = info[p]["base_ratio"]
        acap = math.floor(N - tau * N)
        k = acap + 1 - bu
        rows.append(dict(paper=p, N=N, base_unt=bu, base_ratio=br,
                         acap=acap, k_need=k, is_pass=br >= tau))
    return rows


print("=" * 100)
print("表 1 τ 扫描（.005 步长）")
print("=" * 100)
print("%-6s %-5s %-7s %-7s %-7s %-7s %s"
      % ("τ", "PASS", "k中位", "k min", "k max", "k≤1篇数", "新增通过篇"))

table = []
prev_pass = set()
for tau in TAUS:
    rows = scan(tau)
    ps = [r for r in rows if r["is_pass"]]
    ks = sorted(r["k_need"] for r in ps)
    cur = set(r["paper"] for r in ps)
    new = cur - prev_pass if prev_pass else set()
    rec = dict(tau=tau, n_pass=len(ps), median=ks[len(ks) // 2] if ks else None,
               min=ks[0] if ks else None, max=ks[-1] if ks else None,
               n_k_le1=sum(1 for x in ks if x <= 1),
               newly_pass=sorted(new) if prev_pass else [])
    table.append(rec)
    if tau in (0.70, 0.80, 0.85, 0.88, 0.89, 0.90, 0.91, 0.92, 0.95, 0.99):
        print("%-6.3f %-5d %-7s %-7s %-7s %-7d %s"
              % (tau, rec["n_pass"], rec["median"], rec["min"], rec["max"],
                 rec["n_k_le1"], ",".join(x[-8:] for x in rec["newly_pass"][:4])))
    prev_pass = cur

# 找 PASS 篇数的最大跳变
print()
print("=" * 100)
print("表 2 PASS 篇数随 τ 的跳变（找「陡崖」）")
print("=" * 100)
jumps = []
for i in range(1, len(table)):
    d = table[i]["n_pass"] - table[i - 1]["n_pass"]
    if abs(d) >= 2:
        jumps.append((table[i - 1]["tau"], table[i]["tau"], d,
                      table[i - 1]["n_pass"], table[i]["n_pass"]))
for a, b, d, n0, n1 in jumps:
    print("  τ %.3f → %.3f : PASS %d → %d  (%+d)" % (a, b, n0, n1, d))
if not jumps:
    print("  无 ≥2 的跳变（PASS 篇数随 τ 平滑下降）")

# τ 的安全上限
print()
print("=" * 100)
print("表 3 「保证容量 ≥ M」的 τ 上限")
print("=" * 100)
for M in (3, 5, 10, 20):
    print("  M = %d：" % M)
    caps = []
    for p in papers:
        N = info[p]["n"]
        bu = info[p]["base_untraced"]
        br = info[p]["base_ratio"]
        # τ ≤ 1 − (M−1+bu)/N
        tmax = 1 - (M - 1 + bu) / N
        caps.append((p, tmax, br, bu, N))
    # 只看在 τ=0.90 下 PASS 的篇（它们是「能被这个门接受」的篇）
    pass90 = [c for c in caps if c[2] >= 0.90]
    if not pass90:
        print("     （τ=0.90 下无 PASS 篇）")
        continue
    worst = min(pass90, key=lambda c: c[1])
    print("     12 篇中的约束最紧者：%s  N=%d base_unt=%d  ⇒  τ 必须 ≤ %.4f"
          % (worst[0], worst[4], worst[3], worst[1]))
    print("     ⇒ 若取 M=%d，则 τ 上限 = %.4f（当前 0.90 %s）"
          % (M, worst[1], "超出" if worst[1] < 0.90 else "满足"))

# 0.90 处的明细
print()
print("=" * 100)
print("表 4 τ=0.90 的明细（当前设定）")
print("=" * 100)
rows90 = scan(0.90)
ps90 = [r for r in rows90 if r["is_pass"]]
print("  PASS %d 篇 / 共 %d 篇" % (len(ps90), len(rows90)))
print("  k_need：min=%d 中位=%d max=%d   k≤1 的篇数=%d"
      % (min(r["k_need"] for r in ps90),
         sorted(r["k_need"] for r in ps90)[len(ps90) // 2],
         max(r["k_need"] for r in ps90),
         sum(1 for r in ps90 if r["k_need"] <= 1)))
print("  余量最小的三篇：")
for r in sorted(ps90, key=lambda x: x["base_ratio"])[:3]:
    print("    %-14s base_ratio=%.4f  N=%d  base_unt=%d  k_need=%d"
          % (r["paper"], r["base_ratio"], r["N"], r["base_unt"], r["k_need"]))

out = os.path.join(_dir_of('evidence'), "tau_scan.json")
json.dump(dict(taus=TAUS, table=table, jumps=jumps,
               detail_090=[dict(paper=r["paper"], N=r["N"], base_unt=r["base_unt"],
                                base_ratio=round(r["base_ratio"], 6),
                                k_need=r["k_need"]) for r in rows90]),
          io.open(out, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print()
print("已写", out)
