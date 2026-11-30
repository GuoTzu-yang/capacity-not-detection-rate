#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 1 主估计量：有效判别覆盖率（Effective Discriminating Coverage, EDC）

定义：
  对论文每个数值 token a（小数位 d），定义它「有判别力」当且仅当
    a 在 pool 里有出处，**且** a 的一个最小改动（整数 ±1；小数末位 +1）**在 pool 里无出处**
  只有这样的 token 才能区分「真数」与「改一个最小单位的错数」。

  EDC = |有判别力的 token| / |N|

为什么要这个量：
  「可溯源率 100%」不说明任何事——87% 的整数即使写成 ±1 也照样通过。
  EDC 才是「这个门真正能核出多少」。
"""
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
pool = V.collect_output_numbers(
    V.load_outputs(os.path.join(M, "03-样本", "被审计报告")))

# pool 索引：精确值集合（用于「是否存在相等」）
EPS = 1e-12
pool_sorted = sorted(pool)


def has_value(x, tol=EPS):
    """pool 里是否有数等于 x（含百分比换算）"""
    for scale in (1.0, 100.0, 0.01):
        target = x / scale
        # 二分找最近
        import bisect
        i = bisect.bisect_left(pool_sorted, target)
        for j in (i - 1, i, i + 1):
            if 0 <= j < len(pool_sorted):
                if abs(pool_sorted[j] - target) <= max(tol, EPS):
                    return True
    return False


rows = []
for tok, _line in cand:
    try:
        a = float(tok)
    except ValueError:
        continue
    d = V._written_decimals(tok)
    cls = ("int" if d == 0 else
           ("sci" if "e" in tok.lower() else
            ("%ddp" % d if d <= 2 else ">=3dp")))
    present = has_value(a)
    # 最小改动
    if d == 0:
        pert = [a + 1.0, a - 1.0]
    else:
        step = 10 ** (-d)
        pert = [a + step, a - step]
    pert_in = sum(1 for x in pert if has_value(x))
    discriminating = present and pert_in == 0
    rows.append(dict(tok=tok, a=a, dec=d, cls=cls, present=present,
                     pert_in=pert_in, disc=discriminating))

print("=" * 78)
print("有效判别覆盖率 EDC")
print("=" * 78)
n = len(rows)
n_pres = sum(1 for r in rows if r["present"])
n_disc = sum(1 for r in rows if r["disc"])
print("  N（全部 token）          : %d" % n)
print("  有出处（present）        : %d（%.1f%%）" % (n_pres, 100.0 * n_pres / n))
print("  **有判别力（disc）**     : **%d（%.1f%%）**"
      % (n_disc, 100.0 * n_disc / n))
print()
print("  ⇒ 「可溯源率 %.1f%%」与「有效判别覆盖率 %.1f%%」的差，"
      % (100.0 * n_pres / n, 100.0 * n_disc / n))
print("     就是「改成错数也照样通过」的部分。")

print()
print("=" * 78)
print("按形态分层")
print("=" * 78)
print("  类别     n   present   pert∈pool  **disc**   EDC")
print("  " + "-" * 60)
by = {}
for r in rows:
    by.setdefault(r["cls"], []).append(r)
for k in ("int", "1dp", "2dp", ">=3dp", "sci"):
    rs = by.get(k)
    if not rs:
        continue
    p = sum(1 for r in rs if r["present"])
    q = sum(1 for r in rs if r["pert_in"] > 0)
    dd = sum(1 for r in rs if r["disc"])
    print("  %-7s %4d  %6d    %8d    %6d   %5.1f%%"
          % (k, len(rs), p, q, dd, 100.0 * dd / len(rs)))

print()
print("=" * 78)
print("有判别力的 token 全表（小数位 → token）")
print("=" * 78)
disc = [r for r in rows if r["disc"]]
print("  共 %d 个：" % len(disc))
for r in disc:
    print("    %-12s %-6s dec=%d" % (r["tok"], r["cls"], r["dec"]))

print()
print("=" * 78)
print("对照：论文自报的三个数")
print("=" * 78)
print("  我刚量的 EDC            = %.1f%%（%d/%d）" % (100.0 * n_disc / n,
                                                     n_disc, n))
print("  论文 §4 报的「可单点触发」= 1.3%%（3/232）")
print("  论文 §4 报的「整数不判」 = 69.8%%（162/232）")
print()
print("  ⇒ 三个数不同，量的是三件不同的事：")
print("     1.3%  = 我旧定义的「可单点严判」（≥3dp 且唯一）")
print("     69.8% = 整数占比（不是「不判」，是「判据带宽大」）")
print("     %.1f%% = **EDC**：真正能区分真数与最小改动的比例" % (100.0 * n_disc / n))

json.dump(dict(n=n, n_present=n_pres, n_disc=n_disc,
               edc=round(n_disc / n, 4),
               present_rate=round(n_pres / n, 4),
               by_class={k: dict(n=len(v),
                                 present=sum(1 for r in v if r["present"]),
                                 pert_in=sum(1 for r in v if r["pert_in"] > 0),
                                 disc=sum(1 for r in v if r["disc"]))
                          for k, v in by.items()},
               disc_tokens=[dict(tok=r["tok"], cls=r["cls"], dec=r["dec"])
                            for r in disc]),
          io.open(os.path.join(M, "04-证据", "主结果", "edc.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/edc.json")
