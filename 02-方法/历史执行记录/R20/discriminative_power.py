#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 1 主图：判别力（discriminative power）作为 pool 大小的函数

定义：
  D(m) = P(真实数通过 | pool 大小 m) − P(编造数通过 | pool 大小 m)

主张：
  一个「按小数位舍入相等」的溯源判据，其判别力随候选池增大而衰减。
  当 D(m) → 0 时，该门的 traced_ratio 对「真数 vs 编数」不再有区分能力，
  即便 ratio 本身 = 1.0。

这绕开了 κ、绕开了语料重叠、绕开了外部门 —— 是纯构造性 oracle。
"""
import io
import json
import os
import random
import sys

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
sys.path.insert(0, M)
import verify as V                                    # noqa: E402

TEX = os.path.join(M, "out", "final", "paper.tex")
t = io.open(TEX, encoding="utf-8").read()
cand = V.extract_numbers(t)
outputs = V.load_outputs(os.path.join(M, "out", "final"))
pool_all = V.collect_output_numbers(outputs)

real = []
for tok, _l in cand:
    try:
        real.append((float(tok), V._written_decimals(tok)))
    except ValueError:
        continue

# 编造对照 A：「末位 +1」——最难的编造（差一个最小单位）
fake_sub = []
for a, dec in real:
    fake_sub.append((a + 10 ** (-dec) if dec > 0 else a + 0.5, dec))

# 编造对照 B：「完全无关的随机数」——最容易的编造
rng = random.Random(20261129)
lo, hi = min(a for a, _ in real), max(a for a, _ in real)
fake_rand = []
for a, dec in real:
    fb = rng.uniform(lo, hi)
    fake_rand.append((round(fb, dec) if dec > 0 else float(int(fb)), dec))


def pass_rate(items, pool):
    n = 0
    for a, dec in items:
        if any(V._near(a, b, dec) for b in pool):
            n += 1
    return n / len(items) if items else 0.0


print("=" * 78)
print("规模")
print("=" * 78)
print("  真实 token : %d" % len(real))
print("  编造 A（末位+1）: %d 条（最难）" % len(fake_sub))
print("  编造 B（随机）  : %d 条（最容易）" % len(fake_rand))
print("  pool       : %d" % len(pool_all))
print()

SIZES = [3, 10, 30, 60, 100, 200, 300, 500, 1000, 2000, 3000, 5000,
         len(pool_all)]
R = 60
print("=" * 78)
print("D(m) = P(真) − P(编) 曲线（每点重抽 %d 次）" % R)
print("=" * 78)
print("  m       P(真)    P(编A)   P(编B)   D_A      D_B")
print("  " + "-" * 62)
curve = []
for m in SIZES:
    mm = min(m, len(pool_all))
    pr, pa, pb = [], [], []
    for _ in range(R):
        sub = random.sample(pool_all, mm)
        pr.append(pass_rate(real, sub))
        pa.append(pass_rate(fake_sub, sub))
        pb.append(pass_rate(fake_rand, sub))
    mr, ma, mb = sum(pr) / R, sum(pa) / R, sum(pb) / R
    curve.append(dict(m=mm, p_real=round(mr, 4), p_fake_sub=round(ma, 4),
                      p_fake_rand=round(mb, 4),
                      D_sub=round(mr - ma, 4), D_rand=round(mr - mb, 4)))
    print("  %-6d  %.3f    %.3f    %.3f    %+.3f   %+.3f"
          % (mm, mr, ma, mb, mr - ma, mr - mb))

print()
print("=" * 78)
print("读图")
print("=" * 78)
last = curve[-1]
print("  在真实 pool（%d）下：" % last["m"])
print("    P(真) = %.3f   P(编A, 末位+1) = %.3f   P(编B, 随机) = %.3f"
      % (last["p_real"], last["p_fake_sub"], last["p_fake_rand"]))
print("    D_A = %+.3f（真数 vs 末位+1 的区分力）" % last["D_sub"])
print("    D_B = %+.3f（真数 vs 随机数的区分力）" % last["D_rand"])
print()

# 找 D_A 降到 0.2 以下的最大 m
thr = 0.2
ok_m = [c["m"] for c in curve if c["D_sub"] >= thr]
print("  D_A ≥ %.1f 的最大 pool 大小：%s" % (thr, max(ok_m) if ok_m else "无"))
print("  ⇒ 越过该点后，门对「末位 +1」这类最难的编造失去判别力")

print()
print("=" * 78)
print("与 MedSci 的判据对照（拓扑/判据类型）")
print("=" * 78)
print("  本文的判据      : round(b, decimals(a)) == a   ← 容差随 a 的小数位变化")
print("  MedSci 的判据   : SHA-256 over every input and derived table + per-column")
print("                    value hash              ← 精确比对，**无容差**")
print()
print("  ⇒ 精确比对不会饱和：编造数改一个字节就 hash 不同。")
print("  ⇒ 所以饱和是**判据类型**的函数，不是工具好坏的函数。")
print("  ⇒ 这正是可跨门检验的主张：凡是「带容差的数值比对」都会饱和。")

json.dump(dict(n_real=len(real), n_pool=len(pool_all), R=R,
               curve=curve, thr=thr,
               max_m_with_D_ge_thr=max(ok_m) if ok_m else None),
          io.open(os.path.join(M, "out", "discriminative_power.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/discriminative_power.json")
