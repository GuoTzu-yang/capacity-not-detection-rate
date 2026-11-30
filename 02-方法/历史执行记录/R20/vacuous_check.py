#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 1 核心验证：整数 token 的判定是不是 vacuous？

假设 H：对整数 a（0 位小数），round(b,0)==a 只要 pool 里有一个 b ∈ [a-0.5, a+0.5]
        就通过。若 pool 有几百个数，则几乎必然通过 ⇒ 「假判定」。

若 H 成立，则：
  · 「整数 69.8% 结构上不判」是**错的**
  · 真相是「整数被判了，但判定是 vacuous（容差 ±0.5）」
  · 覆盖率应改名为「严判覆盖率」= |可严判| / |N|

验证方法：
  1. 取 pool = collect_output_numbers(load_outputs('out/final'))
  2. 对每个 token a，数 pool 里有几个 b 满足 _near(a, b, decimals(a))
  3. 按小数位数分层报「平均可解释数」
"""
import io
import os
import sys
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
sys.path.insert(0, M)
import verify as V                                    # noqa: E402

TEX = os.path.join(M, "out", "final", "paper.tex")
t = io.open(TEX, encoding="utf-8").read()

cand = V.extract_numbers(t)
outputs = V.load_outputs(os.path.join(M, "out", "final"))
pool = V.collect_output_numbers(outputs)
print("=" * 78)
print("规模")
print("=" * 78)
print("  论文 token（N）  : %d" % len(cand))
print("  输出池（pool）    : %d 个数" % len(pool))
print("  pool 的范围       : [%.6g, %.6g]" % (min(pool), max(pool)) if pool else "空")
print()


def cls(tok):
    tt = str(tok).strip().replace("\u2212", "-").rstrip("%").replace(",", "")
    if "e" in tt.lower():
        return "sci"
    if "." not in tt:
        return "int"
    d = len(tt.split(".")[1])
    return "%ddp" % d if d <= 2 else ">=3dp"


print("=" * 78)
print("逐 token：pool 里有多少个数能「解释」它")
print("=" * 78)
rows = []
for tok, line in cand:
    try:
        a = float(tok)
    except ValueError:
        continue
    dec = V._written_decimals(tok)
    expl = [b for b in pool if V._near(a, b, dec)]
    rows.append(dict(tok=tok, a=a, dec=dec, cls=cls(tok),
                     n_expl=len(expl),
                     min_gap=min((abs(b - a) for b in expl), default=None)))

by = {}
for r in rows:
    by.setdefault(r["cls"], []).append(r)
print("  类别     n     平均可解释数   中位数   max   0 个的比例")
print("  " + "-" * 66)
for k in ("int", "1dp", "2dp", ">=3dp", "sci"):
    rs = by.get(k)
    if not rs:
        continue
    ns = sorted(r["n_expl"] for r in rs)
    avg = sum(ns) / len(ns)
    med = ns[len(ns) // 2]
    zero = sum(1 for x in ns if x == 0)
    print("  %-7s %4d   %10.1f   %7d   %4d   %5.1f%%"
          % (k, len(rs), avg, med, max(ns), 100.0 * zero / len(rs)))

print()
print("=" * 78)
print("假设 H 的检验")
print("=" * 78)
ints = by.get("int", [])
if ints:
    ns = [r["n_expl"] for r in ints]
    print("  整数 token %d 个：" % len(ints))
    print("    平均可解释数 %.1f；中位 %d；最大 %d"
          % (sum(ns) / len(ns), sorted(ns)[len(ns) // 2], max(ns)))
    print("    ≥1 个可解释的占 %.1f%%" % (100.0 * sum(1 for x in ns if x >= 1)
                                        / len(ns)))
    print("    ≥10 个可解释的占 %.1f%%" % (100.0 * sum(1 for x in ns if x >= 10)
                                         / len(ns)))
    print()
    print("  ⇒ 若平均可解释数 >> 1，则整数判定是 **vacuous**（几乎必然通过）")
    print("     这不等于「不判」，而是「判得没有意义」")
    print()
    # 举例
    print("  样例（可解释数最多的 5 个整数）：")
    for r in sorted(ints, key=lambda z: -z["n_expl"])[:5]:
        print("     %-8s 可解释数 %3d  最小间距 %.4g"
              % (r["tok"], r["n_expl"],
                 r["min_gap"] if r["min_gap"] is not None else -1))

print()
print("=" * 78)
print("结论候选")
print("=" * 78)
n_all = len(rows)
n_strict = len(by.get(">=3dp", []))
print("  N（全部 token）              : %d" % n_all)
print("  可严判（≥3dp）               : %d（%.1f%%）" % (n_strict,
                                                      100.0 * n_strict / n_all))
print("  整数（容差 ±0.5）            : %d（%.1f%%）"
      % (len(ints), 100.0 * len(ints) / n_all))
print()
print("  ⇒ 若 H 成立，论文里必须改为：")
print("     「覆盖率」应定义为**严判覆盖率** = 3/232 = 1.3%")
print("     整数 token 不是「不判」，而是「判据在 0 位小数下退化为区间包含」")

import json
json.dump(dict(n_tokens=n_all, n_pool=len(pool),
               by_class={k: dict(n=len(v),
                                 mean_expl=round(sum(r["n_expl"] for r in v)
                                                 / len(v), 2),
                                 max_expl=max(r["n_expl"] for r in v),
                                 frac_zero=round(sum(1 for r in v
                                                     if r["n_expl"] == 0)
                                                 / len(v), 4))
                          for k, v in by.items()},
               samples=[dict(tok=r["tok"], cls=r["cls"], n_expl=r["n_expl"])
                        for r in sorted(rows, key=lambda z: -z["n_expl"])[:20]]),
          io.open(os.path.join(M, "out", "vacuous_check.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/vacuous_check.json")
