#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P4 修正后的重判：算 4 分类 κ / 二分类 κ / PABAK / base rate

同时给千问要求的两个东西：
  · 正类一致率（不依赖 κ 的稀有类性质）
  · PABAK（预基率调整的偏差校正 κ）
"""
import io
import json
import math
import os
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
S = json.load(io.open(os.path.join(M, "out", "base_rate_sample_v5.json"),
                      encoding="utf-8"))
sents = {s["i"]: s["sentence"] for s in S}
N = len(S)


def load(p):
    g, bad = {}, 0
    for ln in io.open(p, encoding="utf-8", errors="replace"):
        ln = ln.strip()
        if not ln.startswith("{"):
            continue
        try:
            o = json.loads(ln)
        except Exception:                          # noqa: BLE001
            bad += 1
            continue
        if isinstance(o.get("i"), int) and o.get("label"):
            g[o["i"]] = (str(o["label"]).upper(), str(o.get("why") or "")[:110])
    return g, bad


A, ba = load(os.path.join(M, "out", "coderA_212_p4fixed.jsonl"))
B, bb = load(os.path.join(M, "out", "coderB_212_p4fixed.jsonl"))
print("应标 %d；A %d 条（坏 %d）；B %d 条（坏 %d）"
      % (N, len(A), ba, len(B), bb))
common = sorted(set(A) & set(B))
print("共同 %d" % len(common))


def kap(pairs):
    n = len(pairs)
    ag = sum(1 for x, y in pairs if x == y)
    po = ag / n
    ca = Counter(x for x, _ in pairs)
    cb = Counter(y for _, y in pairs)
    cats = sorted(set(list(ca) + list(cb)))
    pe = sum((ca.get(c, 0) / n) * (cb.get(c, 0) / n) for c in cats)
    k = (po - pe) / (1 - pe) if pe < 1 else 0.0
    return n, ag, po, pe, k


p4 = [(A[i][0], B[i][0]) for i in common]
p2 = [("L3" if A[i][0] == "L3" else "X", "L3" if B[i][0] == "L3" else "X")
      for i in common]

n4, ag4, po4, pe4, k4 = kap(p4)
n2, ag2, po2, pe2, k2 = kap(p2)

print()
print("=" * 78)
print("一致性（P4 修正后重判）")
print("=" * 78)
print("  4 分类：一致 %d/%d = %.1f%%  pe=%.4f  kappa=%.3f"
      % (ag4, n4, 100 * po4, pe4, k4))
print("  二分类：一致 %d/%d = %.1f%%  pe=%.4f  kappa=%.3f"
      % (ag2, n2, 100 * po2, pe2, k2))

# PABAK（预基率调整的偏差校正 κ）
pabak = 2 * po2 - 1
print()
print("  二分类 PABAK = 2*po-1 = %.3f  （千问要求补的稳健指标）" % pabak)

# 正类一致率（不依赖 κ）
tp = sum(1 for x, y in p2 if x == "L3" and y == "L3")
ao = sum(1 for x, y in p2 if x == "L3" and y == "X")
bo = sum(1 for x, y in p2 if x == "X" and y == "L3")
nn = sum(1 for x, y in p2 if x == "X" and y == "X")
claim = tp + ao + bo
print()
print("=" * 78)
print("不依赖 κ 的正类可靠性（千问的第一条要求）")
print("=" * 78)
print("  两人都判 L3     = %d" % tp)
print("  仅 A 判 L3      = %d" % ao)
print("  仅 B 判 L3      = %d" % bo)
print("  都不是 L3       = %d" % nn)
print("  被声称过的 L3 总数 = %d（两人并集）" % claim)
print("  ⇒ **两人都认的比例 = %d/%d = %.1f%%**"
      % (tp, claim, 100 * tp / claim if claim else 0))
print("  ⇒ 上一轮（P4 修正前）是 6/24 = 25.0%%")

# base rate
print()
print("=" * 78)
print("base rate（P4 修正后，各去各的 NOISE，不做裁定）")
print("=" * 78)


def wilson(p, m, z=1.96):
    den = 1 + z * z / m
    cen = (p + z * z / (2 * m)) / den
    half = z * math.sqrt(p * (1 - p) / m + z * z / (4 * m * m)) / den
    return max(0.0, cen - half), min(1.0, cen + half)


rates = {}
for nm, dic in (("coderA", A), ("coderB", B)):
    labs = [dic[i][0] for i in common]
    dn = sum(1 for x in labs if x != "NOISE")
    l3 = sum(1 for x in labs if x == "L3")
    p = l3 / dn if dn else 0
    lo, hi = wilson(p, dn) if dn else (0, 0)
    rates[nm] = (l3, dn, p, lo, hi)
    print("  %s：%d/%d = %.1f%%  Wilson 95%% CI [%.1f%%, %.1f%%]"
          % (nm, l3, dn, 100 * p, 100 * lo, 100 * hi))

pa, pb = rates["coderA"][2], rates["coderB"][2]
pm = (pa + pb) / 2
dm = (rates["coderA"][1] + rates["coderB"][1]) / 2
lom, him = wilson(pm, dm)
print("  均值：%.1f%%   合并 CI [%.1f%%, %.1f%%]"
      % (100 * pm, 100 * lom, 100 * him))

print()
print("=" * 78)
print("与 P4 修正前对照")
print("=" * 78)
print("  项                    修正前        修正后")
print("  coderA L3              9             %d" % rates["coderA"][0])
print("  coderB L3             21             %d" % rates["coderB"][0])
print("  4 分类 κ            0.771          %.3f" % k4)
print("  二分类 κ            0.362          %.3f" % k2)
print("  正类一致率          25.0%%          %.1f%%"
      % (100 * tp / claim if claim else 0))
print("  base rate（均值）   9.09%%（裁定）  %.1f%%（未裁定）"
      % (100 * pm))
print()
print("  对照 v2 两条线（成事 下界>10% / 放弃 上界<10%）：")
if lom > 0.10:
    print("    ⇒ **成事线触发**（下界 %.1f%% > 10%%）" % (100 * lom))
elif him < 0.10:
    print("    ⇒ **放弃线触发**（上界 %.1f%% < 10%%）" % (100 * him))
else:
    print("    ⇒ 两条线都未触发（PI 跨 10%%）")

json.dump(dict(n=n4, agree4=ag4, po4=round(po4, 4), pe4=round(pe4, 4),
               kappa4=round(k4, 4),
               agree2=ag2, po2=round(po2, 4), pe2=round(pe2, 4),
               kappa2=round(k2, 4), pabak=round(pabak, 4),
               confusion=dict(both=tp, onlyA=ao, onlyB=bo, neither=nn),
               positive_agreement=round(tp / claim, 4) if claim else 0,
               n_claimed=claim,
               base_rate={k: dict(l3=v[0], denom=v[1], rate=round(v[2], 4),
                                  ci95=[round(v[3], 4), round(v[4], 4)])
                           for k, v in rates.items()},
               mean=dict(rate=round(pm, 4),
                         ci95=[round(lom, 4), round(him, 4)]),
               task="coder_task_v5_p4fixed.md（P4 例子改为真否定/条件/对比 + 12 个量词界限词 + 7 行对照表）"),
          io.open(os.path.join(M, "out", "kappa_212_p4fixed.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/kappa_212_p4fixed.json")
