#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 1 主图：vacuous 是 pool 大小的函数

主张：`traced_ratio` 随 pool 增大单调趋近 1，与「论文是否真的可溯源」无关。

做法：
  对 pool 大小 m ∈ {10, 30, 100, 300, 1000, 3000, 8342}，
  随机抽 m 个数构成小 pool，重算 trace，得 traced_ratio(m) 与
  「整数 token 的可解释数中位数」。
  每个 m 重抽 R=200 次，报均值与 95% 百分位区间。

同时做**构造性负对照**：把论文里的数替换成编造的近似值（如把 23 改成 23.4、
把 0.5918 改成 0.5919），看 traced_ratio 会不会下降。
若**不下降**，说明该指标对"编数"不敏感 ⇒ 更强的主张。
"""
import io
import json
import os
import random
import re
import sys
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
sys.path.insert(0, M)
import verify as V                                    # noqa: E402

TEX = os.path.join(M, "out", "final", "paper.tex")
t = io.open(TEX, encoding="utf-8").read()
cand = V.extract_numbers(t)
outputs = V.load_outputs(os.path.join(M, "out", "final"))
pool_all = V.collect_output_numbers(outputs)
print("N=%d  pool=%d" % (len(cand), len(pool_all)))
print()

rows = []
for tok, _line in cand:
    try:
        a = float(tok)
    except ValueError:
        continue
    rows.append((tok, a, V._written_decimals(tok)))


def trace_ratio(pool):
    """用给定 pool 算 traced_ratio，并返回整数 token 的可解释数中位数"""
    n_tr = 0
    expl_int = []
    for tok, a, dec in rows:
        hit = 0
        for b in pool:
            if V._near(a, b, dec):
                hit += 1
                break
        if hit:
            n_tr += 1
        if dec == 0:
            c = sum(1 for b in pool if V._near(a, b, 0))
            expl_int.append(c)
    r = n_tr / len(rows) if rows else 0
    med = sorted(expl_int)[len(expl_int) // 2] if expl_int else 0
    return r, med


random.seed(20261129)
SIZES = [10, 30, 100, 300, 1000, 3000, len(pool_all)]
R = 100          # 次数（原计划 200，为省时降到 100，写进档）
print("=" * 78)
print("traced_ratio 作为 pool 大小的函数（每点重抽 %d 次）" % R)
print("=" * 78)
print("  pool m   traced_ratio 均值   [2.5%%, 97.5%%]      整数可解释数中位")
print("  " + "-" * 68)
curve = []
for m in SIZES:
    rs, ms = [], []
    for _ in range(R):
        sub = random.sample(pool_all, min(m, len(pool_all)))
        r, md = trace_ratio(sub)
        rs.append(r)
        ms.append(md)
    rs.sort()
    lo, hi = rs[int(0.025 * R)], rs[min(R - 1, int(0.975 * R))]
    avg = sum(rs) / len(rs)
    med_m = sorted(ms)[len(ms) // 2]
    curve.append(dict(m=m, mean=round(avg, 4),
                      ci=[round(lo, 4), round(hi, 4)], med_expl_int=med_m))
    print("  %-7d  %14.4f   [%.4f, %.4f]   %10d" % (m, avg, lo, hi, med_m))

print()
print("=" * 78)
print("构造性负对照：编造的数字会不会降低 traced_ratio？")
print("=" * 78)
# 把每个 token 改成「近似但错」的值：整数 ±0.4，小数末位 +1
fake = []
for tok, a, dec in rows:
    if dec == 0:
        fa = a + 0.4
        ftok = str(int(fa)) if fa == int(fa) else ("%.1f" % fa)
        # 整数改成 x.4 形态（0 位小数下 round 仍等于 a 或 a+0）
        ftok = ("%.1f" % fa)
        fdec = 1
    else:
        fa = a + 10 ** (-dec)        # 末位 +1
        ftok = ("%." + str(dec) + "f") % fa
        fdec = dec
    fake.append((ftok, fa, fdec))


def trace_ratio_custom(rs):
    n_tr = 0
    for tok, a, dec in rs:
        if any(V._near(a, b, dec) for b in pool_all):
            n_tr += 1
    return n_tr / len(rs) if rs else 0


r_real = trace_ratio_custom(rows)
r_fake = trace_ratio_custom(fake)
print("  真实 token 的 traced_ratio : %.4f（%d/%d）"
      % (r_real, round(r_real * len(rows)), len(rows)))
print("  编造 token 的 traced_ratio : %.4f（%d/%d）"
      % (r_fake, round(r_fake * len(rows)), len(rows)))
print("  差：%.4f" % (r_real - r_fake))
print()
if abs(r_real - r_fake) < 0.05:
    print("  ⇒ **编造的数字几乎同样通过** ⇒ 该指标对「编数」不敏感")
    print("     这是比「整数 vacuous」更强的主张：整个 traced/untraced 二分无判别力")
else:
    print("  ⇒ 编造的数字通过率明显更低 ⇒ 该指标有一定判别力")

json.dump(dict(n_tokens=len(rows), n_pool=len(pool_all), R=R,
               curve=curve,
               real_ratio=round(r_real, 4), fake_ratio=round(r_fake, 4),
               fake_insensitive=abs(r_real - r_fake) < 0.05),
          io.open(os.path.join(M, "out", "vacuous_curve.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/vacuous_curve.json")
