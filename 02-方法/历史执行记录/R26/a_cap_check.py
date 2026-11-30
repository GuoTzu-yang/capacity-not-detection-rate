#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""验证千问的闭式：A_cap = ⌊(1−τ)·N⌋，k* = A_cap + 1

核心问题：我说「基线 PASS 时逃逸 100%」听起来像「门被骗了」。
但如果注入造成的 untraced 增量远小于 A_cap，那 E_abs ≈ 1 是**算术必然**，
不是门的缺陷，也不是注入的效力。

用现有 8 篇数据算：
  每篇：N、base_untraced、A_cap=⌊0.1N⌋、剩余容量、注入新增 untraced
  判据：若 新增 << A_cap ⇒ 整篇必然 PASS ⇒ E_abs 必为 1（对已标记的缺陷）
"""
import io
import json
import os
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
d = json.load(io.open(os.path.join(M, "out", "p3_inject_v3.json"),
                      encoding="utf-8"))
papers = {r["paper"]: r for r in d["papers"]}
recs = d["results"]
TAU = 0.9

print("=" * 104)
print("A_cap = ⌊(1−τ)·N⌋ 与实测")
print("=" * 104)
print("  篇            N    base_unt  A_cap  剩余容量  注入n  注入后max_unt  新增  超容量?  PASS?")
print("  " + "-" * 96)

rows = []
by_paper = {}
for r in recs:
    by_paper.setdefault(r["paper"], []).append(r)

for p in sorted(papers):
    v = papers[p]
    N = v["n"]
    bu = v["base_untraced"]
    acap = int((1 - TAU) * N)          # ⌊0.1 N⌋
    remain = acap - bu
    rs = by_paper.get(p, [])
    # ratio = 1 - unt/N  ⇒ unt = (1-ratio)*N
    max_unt = 0
    for r in rs:
        unt_after = (1 - r["ratio"]) * N
        max_unt = max(max_unt, unt_after)
    inc = max_unt - bu
    over = max_unt > acap
    passed = v["base_ratio"] >= TAU
    rows.append(dict(paper=p, N=N, base_unt=bu, acap=acap, remain=remain,
                     n_inj=len(rs), max_unt=round(max_unt, 2),
                     inc=round(inc, 2), over=over, passed=passed,
                     base_ratio=v["base_ratio"]))
    print("  %-13s %4d  %7d  %5d  %7d  %5d  %12.1f  %5.1f  %-7s  %s"
          % (p, N, bu, acap, remain, len(rs), max_unt, inc,
             "是" if over else "否", "PASS" if passed else "FAIL"))

print()
print("=" * 104)
print("判读")
print("=" * 104)
n_over = sum(1 for r in rows if r["over"])
n_inc_small = sum(1 for r in rows if r["inc"] < r["acap"])
print("  注入把 untraced 推过 A_cap 的篇数：%d/%d" % (n_over, len(rows)))
print("  注入增量 < A_cap 的篇数：%d/%d" % (n_inc_small, len(rows)))
print()
print("  关键比值：注入增量 / A_cap")
for r in rows:
    ratio = r["inc"] / r["acap"] if r["acap"] else 0
    print("    %-13s 新增 %5.1f / A_cap %4d = %5.2f  %s"
          % (r["paper"], r["inc"], r["acap"], ratio,
             "⇒ 必 PASS（算术必然）" if ratio < 1 else
             ("⇒ 可能 FAIL" if r["passed"] else "⇒ FAIL")))

print()
print("=" * 104)
print("结论候选")
print("=" * 104)
med_ratio = sorted(r["inc"] / r["acap"] if r["acap"] else 0
                   for r in rows)[len(rows) // 2]
print("  注入增量 / A_cap 中位：%.3f" % med_ratio)
print()
if med_ratio < 0.3:
    print("  ⇒ **我的「基线 PASS 时逃逸 100%」主要是算术必然，不是门的缺陷。**")
    print("     注入 25 条只造成约 %.1f 个新增 untraced，而阈值容差是 0.1×N（几十个）。" % med_ratio)
    print("     ⇒ 要让一篇 FAIL，需要注入约 k* = A_cap + 1 个**有效**缺陷。")
    print("     ⇒ 我的注入器有效率低（多数落入 E_disc/E_cov），所以永远不 FAIL。")
else:
    print("  ⇒ 注入增量已达 A_cap 的量级，E_abs 不是纯算术必然。")

print()
print("  k* 预测（每篇需要多少个有效缺陷才能翻转）：")
for r in rows[:8]:
    print("    %-13s k* = %d + 1 = %d（当前注入 %d 条，有效增量 %.1f）"
          % (r["paper"], r["acap"], r["acap"] + 1, r["n_inj"], r["inc"]))

json.dump(dict(rows=rows, med_ratio=round(med_ratio, 4),
               n_over=n_over, n_inc_small=n_inc_small,
               verdict=("算术必然" if med_ratio < 0.3 else "非纯算术")),
          io.open(os.path.join(M, "out", "a_cap_check.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/a_cap_check.json")
