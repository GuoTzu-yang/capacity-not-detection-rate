#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 1 第四版：pool 的**格点覆盖**，而不是「编造 vs 真实」

前三版都错在同一处：我假设「编造的数不在 pool 里」。
但 pool 有 8342 个数、跨 21 个数量级，「真实 token + 1」很可能就是另一个真实输出值，
于是它 naturally exact —— 那不是门漏检，是我的负对照不成立。

正确的问法不是「编造能否通过」，而是：
  **在什么区间上，pool 的整数格点是「稠密」的？**
  若论文里某整数落在稠密区间，它的溯源就是 vacuous（任何一个邻近整数都有出处）。

做法（纯测量，先不假设）：
  1. 把 pool 分成「整数集合」与「非整数」
  2. 对论文每个整数 token a，看 a 与 a+1 是否都在 pool 整数集合里
  3. 若都在 ⇒ 「相邻整数也有出处」⇒ 该 a 的溯源无区分力
  4. 报不同数量级下的格点密度
"""
import io
import json
import os
import sys
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
sys.path.insert(0, M)
import verify as V                                    # noqa: E402

TEX = os.path.join(M, "out", "final", "paper.tex")
t = io.open(TEX, encoding="utf-8").read()
cand = V.extract_numbers(t)
pool = V.collect_output_numbers(
    V.load_outputs(os.path.join(M, "out", "final")))

pool_int = set()
for b in pool:
    if abs(b - round(b)) <= 1e-12:
        pool_int.add(int(round(b)))
print("N=%d  pool=%d  pool 里的不同整数 %d 个"
      % (len(cand), len(pool), len(pool_int)))
print()

print("=" * 78)
print("pool 整数的分布（按数量级）")
print("=" * 78)
buckets = Counter()
for v in pool_int:
    av = abs(v)
    if av == 0:
        buckets["0"] += 1
    else:
        e = len(str(av)) - 1
        buckets["1e%d" % e] += 1
for k in sorted(buckets, key=lambda s: (s != "0", int(s[2:]) if s != "0" else -1)):
    print("  %-6s %4d 个" % (k, buckets[k]))

print()
print("=" * 78)
print("论文里的整数 token：落在 pool 整数集合里吗？相邻整数也在吗？")
print("=" * 78)
ints = []
for tok, _l in cand:
    try:
        a = float(tok)
    except ValueError:
        continue
    dec = V._written_decimals(tok)
    if dec != 0:
        continue
    ai = int(round(a))
    ints.append((tok, ai, ai in pool_int,
                 (ai + 1) in pool_int, (ai - 1) in pool_int))

n = len(ints)
hit = sum(1 for x in ints if x[2])
hit_p1 = sum(1 for x in ints if x[3])
hit_m1 = sum(1 for x in ints if x[4])
both = sum(1 for x in ints if x[2] and (x[3] or x[4]))
print("  整数 token        : %d" % n)
print("  本身在 pool 里     : %d（%.1f%%）" % (hit, 100.0 * hit / n))
print("  a+1 也在 pool 里   : %d（%.1f%%）" % (hit_p1, 100.0 * hit_p1 / n))
print("  a-1 也在 pool 里   : %d（%.1f%%）" % (hit_m1, 100.0 * hit_m1 / n))
print("  **a 与 a±1 都在** : %d（%.1f%%）  ← 这些 token 的溯源无区分力"
      % (both, 100.0 * both / n))

print()
print("=" * 78)
print("反例（a 在 pool 里但 a±1 不在）—— 这些 token 的溯源是**有**区分力的")
print("=" * 78)
disc = [x for x in ints if x[2] and not (x[3] or x[4])]
print("  数量：%d（%.1f%%）" % (len(disc), 100.0 * len(disc) / n))
for tok, ai, _a, _b, _c in disc[:12]:
    print("    %s" % tok)

print()
print("=" * 78)
print("样例：vacuous 的整数（a 与 a+1 都有出处）")
print("=" * 78)
vac = [x for x in ints if x[2] and (x[3] or x[4])]
for tok, ai, _a, _b, _c in vac[:10]:
    print("    %-8s（%d：本身在；%d 在；%d 在）"
          % (tok, ai, ai + 1 if (ai + 1) in pool_int else -999,
             ai - 1 if (ai - 1) in pool_int else -999))

print()
print("=" * 78)
print("结论（纯测量）")
print("=" * 78)
print("  pool 的不同整数：%d 个" % len(pool_int))
print("  论文整数 token  : %d 个，其中 %d 个（%.1f%%）的相邻整数也有出处"
      % (n, both, 100.0 * both / n))
print()
print("  ⇒ 「相邻整数也有出处」意味着：若把这个整数写错 ±1，溯源仍会通过。")
print("     这不是判据松，是 **pool 的整数格点稠密**。")
print("  ⇒ 因此「整数可溯源」这个说法在格点稠密区是 vacuous 的。")

json.dump(dict(n_tokens=len(cand), n_pool=len(pool),
               n_pool_int=len(pool_int),
               n_int_tokens=n, in_pool=hit, plus1=hit_p1, minus1=hit_m1,
               both_neighbors=both,
               frac_vacuous=round(both / n, 4) if n else 0,
               discriminating=[x[0] for x in disc],
               bucket=dict(buckets)),
          io.open(os.path.join(M, "out", "grid_density.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/grid_density.json")
