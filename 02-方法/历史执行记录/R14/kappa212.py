#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""212 句的 κ + base rate + L3 分歧明细

关键：这次 L3 = 9 vs 21，差 12，必须逐条看分歧在哪一侧。
"""
import io
import json
import math
import os
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
S = json.load(io.open(os.path.join(M, "out", "base_rate_sample_v5.json"),
                      encoding="utf-8"))
N = len(S)
sent = {s["i"]: s["sentence"] for s in S}


def load(path):
    got, bad = {}, 0
    for ln in io.open(path, encoding="utf-8", errors="replace"):
        ln = ln.strip()
        if not ln.startswith("{"):
            continue
        try:
            o = json.loads(ln)
        except Exception:                          # noqa: BLE001
            bad += 1
            continue
        i, lab = o.get("i"), o.get("label")
        if isinstance(i, int) and lab:
            got[i] = (str(lab).strip().upper(), str(o.get("why") or "")[:100])
    return got, bad


A, ba = load(os.path.join(M, "out", "coderA_212.jsonl"))
B, bb = load(os.path.join(M, "out", "coderB_212.jsonl"))
print("应标 %d；coderA %d 条（坏 %d），coderB %d 条（坏 %d）"
      % (N, len(A), ba, len(B), bb))
mA = [i for i in range(1, N + 1) if i not in A]
mB = [i for i in range(1, N + 1) if i not in B]
print("缺：A %d，B %d %s %s" % (len(mA), len(mB), mA[:8], mB[:8]))

common = sorted(set(A) & set(B))
pairs = [(A[i][0], B[i][0]) for i in common]
n = len(pairs)
ag = sum(1 for x, y in pairs if x == y)
po = ag / n
ca, cb = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
cats = sorted(set(list(ca) + list(cb)))
pe = sum((ca.get(c, 0) / n) * (cb.get(c, 0) / n) for c in cats)
kap = (po - pe) / (1 - pe) if pe < 1 else 0.0

print()
print("=" * 78)
print("一致性")
print("=" * 78)
print("  一致 %d/%d = %.1f%%" % (ag, n, 100 * po))
print("  pe = %.3f   kappa = %.3f" % (pe, kap))
print("  coderA：%s" % dict(ca))
print("  coderB：%s" % dict(cb))


def wilson(p, m, z=1.96):
    den = 1 + z * z / m
    cen = (p + z * z / (2 * m)) / den
    half = z * math.sqrt(p * (1 - p) / m + z * z / (4 * m * m)) / den
    return max(0.0, cen - half), min(1.0, cen + half)


print()
print("=" * 78)
print("base rate")
print("=" * 78)
for nm, dic in (("coderA", A), ("coderB", B)):
    labs = [dic[i][0] for i in common]
    dn = sum(1 for x in labs if x != "NOISE")
    l3 = sum(1 for x in labs if x == "L3")
    p = l3 / dn if dn else 0
    lo, hi = wilson(p, dn) if dn else (0, 0)
    print("  %s：%d/%d = %.1f%%  CI [%.1f%%, %.1f%%]"
          % (nm, l3, dn, 100 * p, 100 * lo, 100 * hi))

# L3 分歧明细（决定性）
print()
print("=" * 78)
print("L3 分歧明细（一方判 L3，另一方不判）")
print("=" * 78)
onlyA, onlyB = [], []
for i in common:
    a, b = A[i][0], B[i][0]
    if a == "L3" and b != "L3":
        onlyA.append((i, b, A[i][1], B[i][1]))
    elif b == "L3" and a != "L3":
        onlyB.append((i, a, A[i][1], B[i][1]))
print("  A 判 L3、B 不判：%d 条" % len(onlyA))
for i, other, aw, bw in onlyA[:6]:
    print("    [%03d] B=%s" % (i, other))
    print("          %s" % sent[i][:130])
    print("          A: %s" % aw[:80])
    print("          B: %s" % bw[:80])
print()
print("  B 判 L3、A 不判：%d 条" % len(onlyB))
for i, other, aw, bw in onlyB[:10]:
    print("    [%03d] A=%s" % (i, other))
    print("          %s" % sent[i][:130])
    print("          A: %s" % aw[:80])
    print("          B: %s" % bw[:80])

# 判断：分歧是否集中在某个谓词
print()
print("=" * 78)
print("B 判 L3 的谓词分布（看它是否系统性用了某条）")
print("=" * 78)
from collections import Counter as C2
pred = C2()
for i in common:
    if B[i][0] == "L3":
        w = B[i][1]
        for tag in ("P1", "P2", "P3", "P4"):
            if w.startswith(tag) or (" " + tag) in w[:6]:
                pred[tag] += 1
                break
        else:
            pred["(未标谓词)"] += 1
print("  %s" % dict(pred))
predA = C2()
for i in common:
    if A[i][0] == "L3":
        w = A[i][1]
        for tag in ("P1", "P2", "P3", "P4"):
            if w.startswith(tag) or (" " + tag) in w[:6]:
                predA[tag] += 1
                break
        else:
            predA["(未标谓词)"] += 1
print("  A：%s" % dict(predA))

json.dump(dict(n_both=n, agree=ag, po=round(po, 4), pe=round(pe, 4),
               kappa=round(kap, 4), distA=dict(ca), distB=dict(cb),
               n_onlyA_L3=len(onlyA), n_onlyB_L3=len(onlyB),
               predB=dict(pred), predA=dict(predA),
               missing=dict(A=mA, B=mB)),
          io.open(os.path.join(M, "out", "kappa_212.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/kappa_212.json")
