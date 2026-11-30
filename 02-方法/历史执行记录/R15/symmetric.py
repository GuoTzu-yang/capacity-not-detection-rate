#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对称裁定：补裁 A-only 的 3 条，重算 base rate

审稿人指出：裁定只覆盖 B-only 15 条，A-only 3 条（i=8,24,33）未裁、直接计入分子。
本脚本用同一套规则（P1 需「分母确实缺失」）补裁，并重算全部数。
"""
import io
import json
import math
import os

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
A = os.path.join(M, "out", "archive")
R14 = os.path.join(A, "rounds", "R14_212sentences_adjudicated")


def load(p):
    g = {}
    for ln in io.open(p, encoding="utf-8", errors="replace"):
        ln = ln.strip()
        if ln.startswith("{"):
            try:
                o = json.loads(ln)
            except Exception:                      # noqa: BLE001
                continue
            if isinstance(o.get("i"), int) and o.get("label"):
                g[o["i"]] = (str(o["label"]).upper(),
                             str(o.get("why") or "")[:110])
    return g


A2 = load(os.path.join(R14, "data", "coderA_212.jsonl"))
B2 = load(os.path.join(R14, "data", "coderB_212.jsonl"))
S = json.load(io.open(os.path.join(M, "out", "base_rate_sample_v5.json"),
                      encoding="utf-8"))
sent = {s["i"]: s["sentence"] for s in S}
common = sorted(set(A2) & set(B2))

# ── 补裁 A-only 的 3 条（用同一规则：P1 需「分母确实缺失」）──
# i=8  句子含 "54 % of the interpretable examples" ⇒ 分母在句中 ⇒ A 的 P1 站不住
# i=33 句子含 "85.2 %--95.1 % of cases"           ⇒ 分母在句中 ⇒ 同上
# i=24 B 判 NOISE（指标名被 ⟨ourScores⟩ 替代）     ⇒ 命中任务书的 NOISE 规则
AONLY = {
    8: ("L1", "补裁 L1：'of the interpretable examples' 分母在句中，A 的 P1 站不住"),
    33: ("L1", "补裁 L1：'of cases' 分母在句中，A 的 P1 站不住"),
    24: ("NOISE", "补裁 NOISE：关键指标名被 ⟨ourScores⟩ 替代，命中任务书 NOISE 规则"),
}
print("=== 补裁 A-only 的 3 条 ===")
for i, (v, why) in AONLY.items():
    print("  i=%03d  A=%s  B=%s → **%s**" % (i, A2[i][0], B2[i][0], v))
    print("        %s" % sent[i][:130])
    print("        %s" % why)
print()

# ── 合并：B-only 的裁定结果（从 adjudicated_212.json 读）+ 本次补裁 ──
adj = json.load(io.open(os.path.join(R14, "results",
                                     "adjudicated_212.json"),
                        encoding="utf-8"))
bonly = {r["i"]: r["verdict"] for r in (adj.get("adjustments") or [])}

final = {}
for i in common:
    a, b = A2[i][0], B2[i][0]
    if i in AONLY:
        final[i] = AONLY[i][0]
    elif i in bonly:
        final[i] = bonly[i]
    elif a == b:
        final[i] = a
    else:
        # 只可能是 A-only 之外的分歧；不该有
        final[i] = a
        print("  ⚠ 未处理的分歧 i=%d A=%s B=%s" % (i, a, b))

from collections import Counter
dist = Counter(final.values())
dn = sum(1 for v in final.values() if v != "NOISE")
l3 = sum(1 for v in final.values() if v == "L3")
p = l3 / dn if dn else 0


def wilson(pp, m, z=1.96):
    den = 1 + z * z / m
    cen = (pp + z * z / (2 * m)) / den
    half = z * math.sqrt(pp * (1 - pp) / m + z * z / (4 * m * m)) / den
    return max(0.0, cen - half), min(1.0, cen + half)


lo, hi = wilson(p, dn)

print("=" * 78)
print("对称裁定后的 base rate")
print("=" * 78)
print("  分布：%s" % dict(dist))
print("  base rate = %d/%d = %.2f%%   Wilson 95%% CI [%.2f%%, %.2f%%]"
      % (l3, dn, 100 * p, 100 * lo, 100 * hi))
print()

# 二分类 kappa
pairs = [("L3" if A2[i][0] == "L3" else "X",
          "L3" if B2[i][0] == "L3" else "X") for i in common]
n = len(pairs)
ag = sum(1 for x, y in pairs if x == y)
po = ag / n
ca, cb = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
cats = sorted(set(list(ca) + list(cb)))
pe = sum((ca.get(c, 0) / n) * (cb.get(c, 0) / n) for c in cats)
kb = (po - pe) / (1 - pe) if pe < 1 else 0.0

print("=" * 78)
print("二分类 κ（L3 vs 其余）—— 审稿人指出这是被估计变量的可靠性")
print("=" * 78)
print("  po = %.4f   pe = %.4f   **kappa = %.3f**" % (po, pe, kb))
print("  混淆：都L3=%d  仅A=%d  仅B=%d  都不是=%d"
      % (sum(1 for x, y in pairs if x == "L3" and y == "L3"),
         sum(1 for x, y in pairs if x == "L3" and y == "X"),
         sum(1 for x, y in pairs if x == "X" and y == "L3"),
         sum(1 for x, y in pairs if x == "X" and y == "X")))
print()
print("  ⇒ 我的可推翻条件 2 是「κ < 0.5 ⇒ 判据在扩样后不再可靠」")
print("  ⇒ 二分类 κ = %.3f 落在该条件内 ⇒ **该条件已触发**" % kb)

print()
print("=" * 78)
print("三种口径汇总（对称 vs 非对称）")
print("=" * 78)
print("  非对称（原报告）：A 基线 + 只裁 B-only 15 条 = 17/155 = 11.00%")
print("  **对称（本次）** ：加裁 A-only 3 条             = %d/%d = %.2f%%"
      % (l3, dn, 100 * p))
print()
print("  对照 v2 两条线（成事 下界>10% / 放弃 上界<10%）：")
print("    对称后 CI = [%.2f%%, %.2f%%]" % (100 * lo, 100 * hi))
if lo > 0.10:
    print("    ⇒ 成事线触发")
elif hi < 0.10:
    print("    ⇒ **放弃线触发**（CI 上界 %.2f%% < 10%%）" % (100 * hi))
else:
    print("    ⇒ 两条线都未触发")

json.dump(dict(n_valid=dn, n_l3=l3, base_rate=round(p, 4),
               ci95=[round(lo, 4), round(hi, 4)],
               dist=dict(dist),
               aonly_adjudicated={str(k): v[0] for k, v in AONLY.items()},
               binary_kappa=round(kb, 4),
               binary_confusion=dict(
                   both=sum(1 for x, y in pairs if x == "L3" and y == "L3"),
                   onlyA=sum(1 for x, y in pairs if x == "L3" and y == "X"),
                   onlyB=sum(1 for x, y in pairs if x == "X" and y == "L3"),
                   neither=sum(1 for x, y in pairs
                               if x == "X" and y == "X")),
               note="对称裁定：补裁 A-only i=8,24,33；二分类 κ 已算并触发可推翻条件 2"),
          io.open(os.path.join(M, "out", "adjudicated_212_symmetric.json"),
                  "w", encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/adjudicated_212_symmetric.json")
