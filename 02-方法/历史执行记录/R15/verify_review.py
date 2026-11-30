#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核实审稿人的四条最致命指控

M6  232 这个分母在归档里存在吗？（归档 coverage-test.json 说 729/597/37/5.08）
M3  二分类（L3 vs 非 L3）的 κ 是多少？（报告只给 4 分类 0.771）
M4  裁定是脚本还是人？A-only 的 3 条裁了吗？
M2  212 句里有多少与 R13 的 186 句逐字相同？
"""
import io
import json
import os

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
A = os.path.join(M, "out", "archive")

print("=" * 78)
print("M6：232 这个分母在归档里存在吗？")
print("=" * 78)
cov = os.path.join(A, "rounds", "R04_controlled_injection", "results",
                   "coverage-test.json")
if os.path.exists(cov):
    d = json.load(io.open(cov, encoding="utf-8"))
    print("  归档 coverage-test.json：")
    for k in ("total", "by_class", "judged", "unjudged", "coverage",
              "gate_reported_integers"):
        if k in d:
            print("    %-24s %s" % (k, d[k]))
    print()
    print("  报告写的是：判定覆盖 3/232 = 1.3%；整数 162/232 = 69.8%")
    print("  归档给的是：total %s，judged %s，coverage %s%%"
          % (d.get("total"), d.get("judged"), d.get("coverage")))
    print("  ⇒ 232 是否出现：%s" % (232 in
                                    [d.get("total"), d.get("judged"),
                                     d.get("unjudged")]))
else:
    print("  文件不存在")

# 找 232 在全归档里
print()
print("  全归档搜 '232'：")
hits = []
for root, _dd, fs in os.walk(A):
    for f in fs:
        if not f.endswith((".json", ".md", ".jsonl")):
            continue
        p = os.path.join(root, f)
        try:
            t = io.open(p, encoding="utf-8", errors="replace").read()
        except Exception:                          # noqa: BLE001
            continue
        if "232" in t:
            hits.append(os.path.relpath(p, A))
print("    命中 %d 个文件：%s" % (len(hits), hits[:8]))

print()
print("=" * 78)
print("M3：二分类（L3 vs 非 L3）的 κ")
print("=" * 78)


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
                g[o["i"]] = str(o["label"]).upper()
    return g


Ap = os.path.join(A, "rounds", "R14_212sentences_adjudicated", "data",
                  "coderA_212.jsonl")
Bp = os.path.join(A, "rounds", "R14_212sentences_adjudicated", "data",
                  "coderB_212.jsonl")
A2, B2 = load(Ap), load(Bp)
common = sorted(set(A2) & set(B2))
print("  共同条目：%d" % len(common))


def kap(pairs):
    n = len(pairs)
    ag = sum(1 for x, y in pairs if x == y)
    po = ag / n
    from collections import Counter as C
    ca = C(x for x, _ in pairs)
    cb = C(y for _, y in pairs)
    cats = sorted(set(list(ca) + list(cb)))
    pe = sum((ca.get(c, 0) / n) * (cb.get(c, 0) / n) for c in cats)
    k = (po - pe) / (1 - pe) if pe < 1 else 0.0
    return n, ag, po, pe, k


# 4 分类
print("  4 分类：n=%d agree=%d po=%.4f pe=%.4f kappa=%.3f"
      % kap([(A2[i], B2[i]) for i in common]))
# 二分类
pairs2 = []
for i in common:
    pairs2.append(("L3" if A2[i] == "L3" else "X",
                   "L3" if B2[i] == "L3" else "X"))
n, ag, po, pe, k = kap(pairs2)
print("  二分类（L3 vs 其余）：n=%d agree=%d po=%.4f pe=%.4f kappa=%.3f"
      % (n, ag, po, pe, k))
# 混淆
tp = sum(1 for i in common if A2[i] == "L3" and B2[i] == "L3")
ao = sum(1 for i in common if A2[i] == "L3" and B2[i] != "L3")
bo = sum(1 for i in common if A2[i] != "L3" and B2[i] == "L3")
print("    混淆：两人都 L3 = %d；仅 A = %d；仅 B = %d；都不是 = %d"
      % (tp, ao, bo, len(common) - tp - ao - bo))
print("  ⇒ 审稿人说二分类 κ≈0.362、仅 A 的 3 条 —— 复核：仅 A = %d 条" % ao)

print()
print("=" * 78)
print("M4：裁定是脚本还是人？A-only 的 3 条裁了吗？")
print("=" * 78)
adjp = os.path.join(A, "rounds", "R14_212sentences_adjudicated", "results",
                    "adjudicated_212.json")
adj = json.load(io.open(adjp, encoding="utf-8"))
print("  裁定条数：%d" % adj.get("n_adj"))
print("  基线：%s" % adj.get("baseline"))
print("  规则：%s" % adj.get("rule"))
rows = adj.get("adjustments") or []
print("  被裁的 i 值：%s" % [r["i"] for r in rows])
print("  仅 A 判 L3 的 i 值：%s" % [i for i in common
                                   if A2[i] == "L3" and B2[i] != "L3"])
print()
print("  ⇒ 裁定只覆盖 B-only 的 15 条；A-only 的 3 条**未裁**（直接计入分子）")
print("  ⇒ 裁定由 scripts/R14/adjudicate.py 的正则完成（NEG/COND/BOUND/CMP）")

print()
print("=" * 78)
print("M2：212 句与 R13 的 186 句有多少逐字相同？")
print("=" * 78)
s13 = json.load(io.open(os.path.join(A, "rounds",
                                     "R13_186sentences_twocoders",
                                     "results", "v4_extraction.json"),
                        encoding="utf-8"))
s14 = json.load(io.open(os.path.join(A, "rounds",
                                     "R14_212sentences_adjudicated",
                                     "results", "v5_extraction.json"),
                        encoding="utf-8"))
print("  R13：%d 篇 / %d 句" % (s13["n_papers"], s13["n_sentences"]))
print("  R14：%d 篇 / %d 句" % (s14["n_papers"], s14["n_sentences"]))
p13 = set(s13["per_paper"])
p14 = set(s14["per_paper"])
print("  论文重叠：%d / %d（R13 的篇全在 R14 里？%s）"
      % (len(p13 & p14), len(p14), p13 <= p14))

# 句子逐字比对
f13 = os.path.join(M, "out", "base_rate_sample_v4.json")
f14 = os.path.join(M, "out", "base_rate_sample_v5.json")
if os.path.exists(f13) and os.path.exists(f14):
    S13 = json.load(io.open(f13, encoding="utf-8"))
    S14 = json.load(io.open(f14, encoding="utf-8"))
    t13 = {s["sentence"].strip() for s in S13}
    t14 = [s["sentence"].strip() for s in S14]
    same = sum(1 for t in t14 if t in t13)
    print("  212 句里与 186 句逐字相同：%d（%.1f%%）"
          % (same, 100 * same / len(t14)))
    print("  ⇒ 审稿人说 77 句（36.3%%）—— 复核：%d 句（%.1f%%）"
          % (same, 100 * same / len(t14)))
else:
    print("  样本文件缺失，无法比对")
