#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核实两位编码者的文件，算 κ 与 base rate + Wilson CI

v2 的事前线：
  成事线 CI 下界 > 10%
  放弃线 CI 上界 < 10%
"""
import io
import json
import math
import os
import re
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
S = json.load(io.open(os.path.join(M, "out", "base_rate_sample_v4.json"),
                      encoding="utf-8"))
N = len(S)
print("应标句数：%d" % N)


def load(path):
    """读 jsonl（每行一个 JSON），容错：跳过非 JSON 行"""
    got = {}
    bad = 0
    for ln in io.open(path, encoding="utf-8", errors="replace"):
        ln = ln.strip()
        if not ln or not ln.startswith("{"):
            continue
        try:
            o = json.loads(ln)
        except Exception:                          # noqa: BLE001
            bad += 1
            continue
        i = o.get("i")
        lab = o.get("label")
        if isinstance(i, int) and lab:
            got[i] = (str(lab).strip().upper(), str(o.get("why") or "")[:90])
    return got, bad


A, badA = load(os.path.join(M, "out", "coderA_186.jsonl"))
B, badB = load(os.path.join(M, "out", "coderB_186.jsonl"))
print("coderA：%d 条（坏行 %d）" % (len(A), badA))
print("coderB：%d 条（坏行 %d）" % (len(B), badB))

# 缺失
missA = [i for i in range(1, N + 1) if i not in A]
missB = [i for i in range(1, N + 1) if i not in B]
print("coderA 缺：%d 条 %s" % (len(missA), missA[:12]))
print("coderB 缺：%d 条 %s" % (len(missB), missB[:12]))
print()

# 合法标签
VALID = {"L1", "L2", "L3", "NOISE"}
badlab = [(k, v[0]) for k, v in list(A.items()) + list(B.items())
          if v[0] not in VALID]
print("非法标签：%d 个 %s" % (len(badlab), badlab[:8]))
print()

# 只取两边都有的
common = sorted(set(A) & set(B))
print("两边都有：%d 条" % len(common))
if not common:
    raise SystemExit("无共同条目，中止")

pairs = [(A[i][0], B[i][0]) for i in common]
n = len(pairs)
agree = sum(1 for x, y in pairs if x == y)
po = agree / n
ca = Counter(x for x, _ in pairs)
cb = Counter(y for _, y in pairs)
cats = sorted(set(list(ca) + list(cb)))
pe = sum((ca.get(c, 0) / n) * (cb.get(c, 0) / n) for c in cats)
kappa = (po - pe) / (1 - pe) if pe < 1 else 0.0

print("=" * 78)
print("一致性")
print("=" * 78)
print("  一致 %d/%d = %.1f%%" % (agree, n, 100 * po))
print("  pe = %.3f" % pe)
print("  Cohen's kappa = %.3f" % kappa)
print("  coderA 分布：%s" % dict(ca))
print("  coderB 分布：%s" % dict(cb))
print()


def wilson(p, m, z=1.96):
    den = 1 + z * z / m
    cen = (p + z * z / (2 * m)) / den
    half = z * math.sqrt(p * (1 - p) / m + z * z / (4 * m * m)) / den
    return max(0.0, cen - half), min(1.0, cen + half)


print("=" * 78)
print("base rate（各去各的 NOISE）")
print("=" * 78)
res = {}
for name, dic in (("coderA", A), ("coderB", B)):
    labs = [dic[i][0] for i in common]
    denom = sum(1 for x in labs if x != "NOISE")
    l3 = sum(1 for x in labs if x == "L3")
    p = l3 / denom if denom else 0.0
    lo, hi = wilson(p, denom) if denom else (0, 0)
    res[name] = dict(l3=l3, denom=denom, rate=round(p, 4),
                     ci95=[round(lo, 4), round(hi, 4)])
    print("  %s：%d/%d = %.1f%%  Wilson 95%% CI [%.1f%%, %.1f%%]"
          % (name, l3, denom, 100 * p, 100 * lo, 100 * hi))

# 合并估计（把两人都有的条目都算，各算各的分母，取平均）
pa = res["coderA"]["rate"]
pb = res["coderB"]["rate"]
pm = (pa + pb) / 2
dm = (res["coderA"]["denom"] + res["coderB"]["denom"]) / 2
lo_m, hi_m = wilson(pm, dm)
print("  %s：%.1f%%  合并 CI [%.1f%%, %.1f%%]"
      % ("均值", 100 * pm, 100 * lo_m, 100 * hi_m))
print()

print("=" * 78)
print("对照 v2 事前写下的两条线")
print("=" * 78)
lo_min = min(res["coderA"]["ci95"][0], res["coderB"]["ci95"][0])
hi_max = max(res["coderA"]["ci95"][1], res["coderB"]["ci95"][1])
print("  两位的 CI 下界：%.1f%% / %.1f%%" % (
    100 * res["coderA"]["ci95"][0], 100 * res["coderB"]["ci95"][0]))
print("  两位的 CI 上界：%.1f%% / %.1f%%" % (
    100 * res["coderA"]["ci95"][1], 100 * res["coderB"]["ci95"][1]))
print()
if lo_min > 0.10:
    print("  ⇒ **成事线触发**（两位的 CI 下界都 > 10%%）⇒ 冲 Q2 上游")
elif hi_max < 0.10:
    print("  ⇒ **放弃线触发**（两位的 CI 上界都 < 10%%）⇒ 转 experience report")
else:
    print("  ⇒ **两条线都未触发**：CI 跨过 10%，证据不足以判成/判弃")
    print("     需扩样本或改判据（不许移动阈值）")

# 分歧明细
print()
print("=" * 78)
print("分歧 %d 处（前 14）" % (n - agree))
print("=" * 78)
sent = {s["i"]: s["sentence"] for s in S}
shown = 0
for i in common:
    a, b = A[i][0], B[i][0]
    if a == b:
        continue
    if shown >= 14:
        break
    shown += 1
    print("  [%03d] A=%-6s B=%-6s" % (i, a, b))
    print("        %s" % sent.get(i, "")[:120])
    print("        A: %s" % A[i][1][:70])
    print("        B: %s" % B[i][1][:70])

json.dump(dict(n_both=len(common), agree=agree, po=round(po, 4),
               pe=round(pe, 4), kappa=round(kappa, 4),
               distA=dict(ca), distB=dict(cb),
               base_rate=res, mean=dict(rate=round(pm, 4),
                                        ci95=[round(lo_m, 4), round(hi_m, 4)]),
               line_reached=("pass" if lo_min > 0.10 else
                             "abandon" if hi_max < 0.10 else "neither"),
               missing=dict(A=missA, B=missB)),
          io.open(os.path.join(M, "out", "kappa_186.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/kappa_186.json")
