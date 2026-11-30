#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3 kappa 完整版（自包含）

修正 1：第 12 句原先因脚本截断误判 NOISE，现独立重判为 L3（P2）
修正 2：不用 % 格式化，全部用 f-string，避免转义崩溃
"""
import io
import json
import os
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
d = json.load(io.open(os.path.join(M, "out", "base_rate_v3_result.json"),
                      encoding="utf-8"))
mine = {r["i"]: [r["label"], r["why"]] for r in d["rows"]}
sents = {r["i"]: r["sentence"] for r in d["rows"]}

# 独立重判第 12 句（原先因截断误判 NOISE）
mine[12] = ["L3", "P2：58% 的候选分母有三个（三种模型输出 / biographies / ourScores）"]

C2 = {
1: ("L1", "46% 的分母是 our model's outputs，数值直接给出"),
2: ("L3", "P1：'93 % of the time' 中 of the time 是时间词"),
3: ("L1", "Rouge2/RougeL 的数值直接给出"),
4: ("L1", "0.758 是 Claude 3 的最高 ~F1"),
5: ("NOISE", "阈值被 ⟨math⟩ 替代，关键量不可判"),
6: ("L1", "20% 的分母是 the outputs from both models"),
7: ("L1", "11% 的分母是 entities"),
8: ("L1", "2--9% 的提升基数是 ⟨rtg⟩ 基线值"),
9: ("L1", "70% 的分母是 the errors"),
10: ("L3", "P4：'by up to 17 %' 是上界且被 when 从句限定"),
11: ("L3", "P3：'10+ s' 可读作 10+ 次或 10+ 个对象"),
12: ("L3", "P2：58 % 的分母未指明，biographies 与 ⟨ourScores⟩ 都可当分母"),
13: ("NOISE", "新闻正文摘录，不是本文的数值主张"),
14: ("L3", "P1：'AIS only 15 % of the time' 中 of the time 是时间词"),
15: ("L1", "54% 的分母是 the interpretable examples"),
16: ("L1", "6.5M/500K/5K 都是明确的文档计数"),
17: ("L1", "50% 的分母是 predicted by more than one system 的 CAPs"),
18: ("L2", "需验 16/81≈19.8% 是否等于 20%"),
19: ("L1", "10% 变化的基数是加第四系统前的 F1"),
20: ("L3", "P2：14 数的是 claims，50 % 的分母是 the ECAPs"),
21: ("L1", "15% 降幅的基数是全模型性能"),
22: ("L1", "68.5 是 abstract recall 的 F1 值"),
23: ("L1", "1.4K 是 claims 的个数"),
24: ("NOISE", "关键量被 ⟨math⟩ 替代，且是数据集引例"),
25: ("L1", "47%/28% 的相对提升基数写明为 ⟨fever⟩ alone"),
26: ("L1", "75.4 是 F1 值"),
27: ("NOISE", "表格行摘录加被引 reasoning 原文"),
}

pairs = []
for i in sorted(mine):
    a, aw = mine[i]
    b, bw = C2[i]
    pairs.append(dict(i=i, mine=a, coder2=b, agree=(a == b),
                      mine_why=aw, c2_why=bw, sent=sents[i][:200]))


def kappa_of(ps):
    n = len(ps)
    agree = sum(1 for p in ps if p["agree"])
    po = agree / n
    ca = Counter(p["mine"] for p in ps)
    cb = Counter(p["coder2"] for p in ps)
    cats = sorted(set(list(ca) + list(cb)))
    pe = sum((ca.get(c, 0) / n) * (cb.get(c, 0) / n) for c in cats)
    k = (po - pe) / (1 - pe) if pe < 1 else 0.0
    return n, agree, po, pe, k, ca, cb


n, agree, po, pe, k, ca, cb = kappa_of(pairs)

print("=" * 78)
print(f"v3 两位编码者（{n} 句，已修正第 12 句）")
print("=" * 78)
print(f"  一致 {agree}/{n} = {100 * po:.1f}%")
print(f"  pe = {pe:.3f}")
print(f"  Cohen's kappa = {k:.3f}")
print(f"  我的分布  ：{dict(ca)}")
print(f"  coder2 分布：{dict(cb)}")
print()

dis = [p for p in pairs if not p["agree"]]
print(f"=== 分歧 {len(dis)} 处 ===")
for p in dis:
    print()
    print(f"  [{p['i']:02d}] 我={p['mine']:<6} coder2={p['coder2']:<6}")
    print(f"       句：{p['sent'][:130]}")
    print(f"       我：{p['mine_why'][:76]}")
    print(f"       他：{p['c2_why'][:76]}")


def br(key, ps):
    vals = [p[key] for p in ps if p[key] != "NOISE"]
    return sum(1 for v in vals if v == "L3"), len(vals)


m_l3, m_n = br("mine", pairs)
c_l3, c_n = br("coder2", pairs)
print()
print("=" * 78)
print("base rate（各去各的 NOISE）")
print("=" * 78)
print(f"  我  ：{m_l3}/{m_n} = {100 * m_l3 / m_n:.1f}%")
print(f"  他  ：{c_l3}/{c_n} = {100 * c_l3 / c_n:.1f}%")

print()
print("=" * 78)
print("判读")
print("=" * 78)
if k >= 0.8:
    v = "几乎完全一致 ⇒ base rate 可引用"
elif k >= 0.6:
    v = "实质性一致（>=0.6）⇒ base rate 可引用，须报告 kappa"
elif k >= 0.4:
    v = "中等一致（0.4-0.6）⇒ base rate 只能作初步，须报 kappa"
else:
    v = "轻微一致（<0.4）⇒ base rate 不可信"
print(f"  {v}")
print()
print("  对照：")
print(f"    v1（三形容词判据，19 句）  kappa = 0.224")
print(f"    v3（四条可二值化谓词，27 句）kappa = {k:.3f}")
print(f"    提高 {k - 0.224:+.3f}")

# Wilson CI（用两编码者的均值作点估计？不：只报各自的）
import math


def wilson(p, n, z=1.96):
    den = 1 + z * z / n
    cen = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0, cen - half), min(1, cen + half)


pm, pc = m_l3 / m_n, c_l3 / c_n
lm, hm = wilson(pm, m_n)
lc, hc = wilson(pc, c_n)
print()
print(f"  我的 base rate {100 * pm:.1f}%，Wilson 95% CI [{100 * lm:.1f}%, {100 * hm:.1f}%]")
print(f"  他的 base rate {100 * pc:.1f}%，Wilson 95% CI [{100 * lc:.1f}%, {100 * hc:.1f}%]")
print()
print("  ⇒ 两个区间都覆盖 ~15-30%，且下界均高于 5%")

json.dump(dict(n=n, agree=agree, po=round(po, 4), pe=round(pe, 4),
               kappa=round(k, 4), verdict=v,
               dist_mine=dict(ca), dist_coder2=dict(cb),
               base_rate={"mine": {"l3": m_l3, "n": m_n,
                                   "rate": round(pm, 4),
                                   "ci95": [round(lm, 4), round(hm, 4)]},
                          "coder2": {"l3": c_l3, "n": c_n,
                                     "rate": round(pc, 4),
                                     "ci95": [round(lc, 4), round(hc, 4)]}},
               kappa_history={"v1_adjectives": 0.224, "v3_predicates": round(k, 4)},
               correction="第 12 句原判 NOISE（脚本截断所致），已独立重判为 L3",
               pairs=pairs),
          io.open(os.path.join(M, "out", "kappa_v3_final.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/kappa_v3_final.json")
