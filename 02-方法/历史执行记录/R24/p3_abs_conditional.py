#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P3 v3 分解：E_abs 的条件性

观察：基线 ratio ≥ τ 的篇，E_abs 占多数；基线 < τ 的篇，detected 占多数。
检验：按「基线是否 PASS」分组，四段分布是否显著不同。

这是论文的核心机制陈述：
  阈值吸收的规模 = P(基线 PASS) × P(注入被标 | PASS)
"""
import io
import json
import os
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
d = json.load(io.open(os.path.join(M, "out", "p3_inject_v3.json"),
                      encoding="utf-8"))
papers = {r["paper"]: r for r in d["papers"]}
res = d["results"]
TAU = 0.9


def grp(rows):
    return Counter(r["stage"] for r in rows)


print("=" * 92)
print("按「基线是否 PASS」分组")
print("=" * 92)
pass_p = [k for k, v in papers.items() if v["base_ratio"] >= TAU]
fail_p = [k for k, v in papers.items() if v["base_ratio"] < TAU]
print("  基线 PASS（ratio ≥ %.1f）：%d 篇 %s" % (TAU, len(pass_p), pass_p))
print("  基线 FAIL（ratio < %.1f）：%d 篇 %s" % (TAU, len(fail_p), fail_p))
print()

for label, ps in (("基线 PASS", pass_p), ("基线 FAIL", fail_p)):
    rs = [r for r in res if r["paper"] in ps]
    if not rs:
        continue
    c = grp(rs)
    n = len(rs)
    esc = sum(v for k, v in c.items() if k.startswith("E_"))
    print("  %s（%d 篇，%d 条）" % (label, len(ps), n))
    for k in ("E_cov", "E_disc", "E_det", "E_abs", "detected"):
        if c.get(k):
            print("    %-9s %3d  %5.1f%%" % (k, c[k], 100.0 * c[k] / n))
    print("    逃逸 %.1f%%" % (100.0 * esc / n))
    print()

print("=" * 92)
print("逐篇明细（含基线）")
print("=" * 92)
print("  论文           基线ratio  基线unt   PASS?  n   E_cov E_disc E_det E_abs det")
print("  " + "-" * 84)
for k in sorted(papers):
    v = papers[k]
    rs = [r for r in res if r["paper"] == k]
    c = grp(rs)
    print("  %-13s %8.4f  %7d   %-5s %3d  %5d %6d %5d %5d %3d"
          % (k, v["base_ratio"], v["base_untraced"],
             "是" if v["base_ratio"] >= TAU else "否",
             len(rs), c.get("E_cov", 0), c.get("E_disc", 0),
             c.get("E_det", 0), c.get("E_abs", 0), c.get("detected", 0)))

print()
print("=" * 92)
print("机制公式的两个因子")
print("=" * 92)
n_pass = len(pass_p)
n_all = len(papers)
p_pass = n_pass / n_all
rs_pass = [r for r in res if r["paper"] in pass_p]
abs_in_pass = sum(1 for r in rs_pass if r["stage"] == "E_abs")
p_abs_given_pass = abs_in_pass / len(rs_pass) if rs_pass else 0
print("  ① P(基线 PASS)            = %d/%d = %.3f" % (n_pass, n_all, p_pass))
print("  ② P(E_abs | 基线 PASS)    = %d/%d = %.3f"
      % (abs_in_pass, len(rs_pass), p_abs_given_pass))
print("  ③ 乘积 = %.3f" % (p_pass * p_abs_given_pass))
print("     与实测 E_abs 占比 %.3f 相比：%s"
      % (d["stages"].get("E_abs", 0) / d["n"],
         "接近" if abs(p_pass * p_abs_given_pass
                       - d["stages"].get("E_abs", 0) / d["n"]) < 0.05
         else "**不接近，需查**"))
print()
print("  ⇒ 若接近，则 E_abs 可写成这两个因子的乘积，")
print("     这是一个**可预测**的量，而不是事后统计。")

print()
print("=" * 92)
print("误报的影响")
print("=" * 92)
print("  未注入时被标 %d/%d = %.3f%%（中位基线 ratio %.4f）"
      % (d["clean_fp"], d["clean_n"], 100.0 * d["clean_fp"] / d["clean_n"],
         d["base_ratio_median"]))
print()
print("  必须说清：误报**不影响**单条注入的归因（因为注入后的 newnum 是**新值**，")
print("  基线里不该有它）。它影响的是「整篇 ratio」，进而决定该篇能否 PASS。")
print("  而这一点已经通过上面的分组显式建模了。")

json.dump(dict(pass_papers=pass_p, fail_papers=fail_p,
               p_pass=round(p_pass, 4),
               p_abs_given_pass=round(p_abs_given_pass, 4),
               product=round(p_pass * p_abs_given_pass, 4),
               observed_abs_frac=round(d["stages"].get("E_abs", 0) / d["n"], 4),
               by_group={lbl: dict(grp([r for r in res if r["paper"] in ps]))
                         for lbl, ps in (("pass", pass_p), ("fail", fail_p))}),
          io.open(os.path.join(M, "out", "p3_abs_conditional.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/p3_abs_conditional.json")
