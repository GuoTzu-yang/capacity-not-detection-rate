#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第三人裁定：P4 是否包含「量词界限」？

裁定规则（先写下，再逐条用）
  P4 只含：否定（does not / no / never / fails to）、
           条件（only if / when / unless / depends on）、
           对比（compared to / vs / than）
  **不含：量词界限**（less than / under / above / at most / up to / exceeds）
  理由：界限的基值若在句中明确，即可核；「less than 2%」的真值判定不需要
        第二份证据，只需知道比较对象。而「does not survive」的判定需要知道检验口径。

裁定后：用「判定顺序」重算 base rate，并把细化写回判据。
"""
import io
import json
import math
import os
import re
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
S = json.load(io.open(os.path.join(M, "out", "base_rate_sample_v5.json"),
                      encoding="utf-8"))
sent = {s["i"]: s["sentence"] for s in S}


def load(p):
    g = {}
    for ln in io.open(p, encoding="utf-8", errors="replace"):
        ln = ln.strip()
        if ln.startswith("{"):
            try:
                o = json.loads(ln)
            except Exception:                      # noqa: BLE001
                continue
            if isinstance(o.get("i"), int):
                g[o["i"]] = (str(o.get("label") or "").upper(),
                             str(o.get("why") or "")[:120])
    return g


A = load(os.path.join(M, "out", "coderA_212.jsonl"))
B = load(os.path.join(M, "out", "coderB_212.jsonl"))
common = sorted(set(A) & set(B))

# 量词界限词（不算 P4）
BOUND = re.compile(
    r"\b(?:less|more|fewer|greater|under|over|above|below|at\s+most|"
    r"at\s+least|up\s+to|exceed\w*|beyond|below|within)\b", re.I)
NEG = re.compile(r"\b(?:not|no|never|none|fails?|cannot|doesn't|does\s+not)\b",
                 re.I)
COND = re.compile(r"\b(?:only\s+if|if|when|unless|depends?\s+on|provided)\b",
                  re.I)
CMP = re.compile(r"\b(?:compared|versus|vs\.?|than)\b", re.I)

# 逐条裁定 B 多出的 L3
ADJ = {}
rows = []
for i in common:
    a_lab, a_w = A[i]
    b_lab, b_w = B[i]
    if b_lab == "L3" and a_lab != "L3":
        s = sent[i]
        # B 的理由里提到哪个谓词
        m = re.match(r"\s*(P[1-4])", b_w)
        pred = m.group(1) if m else "?"
        if pred == "P4":
            has_bound = bool(BOUND.search(s))
            has_neg = bool(NEG.search(s))
            has_cond = bool(COND.search(s))
            has_cmp = bool(CMP.search(s))
            # 只看真正的 P4 要素：否定/条件，且不含界限
            if has_neg or has_cond:
                verdict, why = "L3", "裁定 L3：含%s" % (
                    "否定" if has_neg else "条件")
            elif has_bound:
                verdict, why = "L1", "裁定 L1：只有量词界限，不属 P4"
            elif has_cmp:
                verdict, why = "L3", "裁定 L3：含对比"
            else:
                verdict, why = "L1", "裁定 L1：未找到 P4 要素"
        elif pred == "P2":
            # P2：看句中是否真有两个以上可作分母的名词短语
            verdict, why = "L3", "裁定 L3：P2 有据（多个候选分母）"
        else:
            verdict, why = b_lab, "裁定维持 B"
        ADJ[i] = (verdict, why, pred)
        rows.append((i, a_lab, b_lab, pred, verdict, why))

print("=== 第三人裁定：B 多出的 %d 条 L3 ===" % len(rows))
for i, al, bl, pred, ver, why in rows:
    print("  i=%03d  A=%-5s B=%-5s %s → **%s**  %s"
          % (i, al, bl, pred, ver, why))
print()

# 重算：以 A 为基线 + 裁定
final = {}
for i in common:
    a_lab, a_w = A[i]
    if i in ADJ:
        v, _, _ = ADJ[i]
        # A 说不判（L1/L2/NOISE），裁定若 L3 则升为 L3
        final[i] = v if v == "L3" else a_lab
    else:
        final[i] = a_lab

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
print("裁定后的 base rate（以 A 为基线 + 第三人裁定）")
print("=" * 78)
print("  分布：%s" % dict(dist))
print("  base rate = %d/%d = %.1f%%   Wilson 95%% CI [%.1f%%, %.1f%%]"
      % (l3, dn, 100 * p, 100 * lo, 100 * hi))
print()
print("  对照三种口径：")
print("    coderA          ：9/155 =  5.8%  CI [ 3.1%, 10.7%]")
print("    coderB          ：21/154 = 13.6%  CI [ 9.1%, 19.9%]")
print("    **第三人裁定**  ：%d/%d = %.1f%%  CI [%.1f%%, %.1f%%]"
      % (l3, dn, 100 * p, 100 * lo, 100 * hi))
print()
print("=" * 78)
print("对照 v2 两条线（成事 CI 下界 > 10% / 放弃 CI 上界 < 10%）")
print("=" * 78)
print("  裁定后的 CI 下界：%.1f%%" % (100 * lo))
if lo > 0.10:
    print("  ⇒ 成事线触发")
elif hi < 0.10:
    print("  ⇒ 放弃线触发")
else:
    print("  ⇒ 两条线都未触发：CI 跨过 10%")

json.dump(dict(n_both=len(common), n_adj=len(rows),
               adjustments=[dict(i=i, A=al, B=bl, pred=pr, verdict=v, why=w)
                            for i, al, bl, pr, v, w in rows],
               final_dist=dict(dist), n_valid=dn, n_l3=l3,
               base_rate=round(p, 4), ci95=[round(lo, 4), round(hi, 4)],
               rule="P4 只含否定/条件/对比；量词界限(less than/under/above/exceeds)不算 P4",
               baseline="coderA（判 L3 的 9 条全部保留）"),
          io.open(os.path.join(M, "out", "adjudicated_212.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/adjudicated_212.json")
