#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""base rate 标注：28 句逐句判 L1/L2/L3

判据：
  L3  真值需要 value 之外的信息（unit / 总体 / 极性）
  L2  只需值之间的关系（算术一致性）
  L1  只需值存在
  NOISE  不是数字主张（表格残留、prompt 文本、新闻引文）—— 不计入分母

标注由单人完成（作者），无第二标注者、无 κ。这是本结果的最大弱点，
在 README 中如实标注。
"""
import io
import json
import os

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
S = json.load(io.open(os.path.join(M, "out", "base_rate_sample.json"),
                      encoding="utf-8"))

# 逐句标注：(标签, 理由)
LABEL = {
1:  ("L3", "50% 的总体不明（'data' 指什么）；902 与 99592 的子集关系需推断"),
2:  ("NOISE", "无小数/百分比（模型名 gpt-3.5-turbo-1106 造成的误报）"),
3:  ("NOISE", "prompt 文本，非论文主张"),
4:  ("L1", "区间 26.99--29.16% 直接陈述，值存在即可"),
5:  ("L3", "58% 的总体歧义：是 removed 的 58% 还是 211 的 58%"),
6:  ("L2", "95+4+1 应=100 的算术一致性；总体（dataset）明确"),
7:  ("L1", "r=0.99 直接陈述"),
8:  ("NOISE", "表格残留（(lr) 1-1 是排版标记）"),
9:  ("NOISE", "表格/图残留（tab:longform-data-statistics figure[t]）"),
10: ("L1", "71.5% 直接陈述（主语被 de_tex 丢失，但值是明确的）"),
11: ("L1", "91% 直接陈述"),
12: ("L1", "<2% 直接陈述"),
13: ("NOISE", "新闻引文（22 岁、18 岁、2.30am 属被引材料，非论文结论）"),
14: ("L3", "'15% of the time' 的总体是 examples 还是 time 不明"),
15: ("NOISE", "表格残留（tabularx 及对齐符）"),
16: ("L1", "54% 的总体明确（interpretable examples）"),
17: ("L1", "0.5 / 0.2 直接陈述"),
18: ("NOISE", "表格残留（claim length & 14.1 & 10.5）"),
19: ("NOISE", "表格残留（tbl:conflicting_evidence / L 0.12 …）"),
20: ("NOISE", "表格残留（tbl:partial_evidence_full / L 0.60 | R 0.30）"),
21: ("L3", "500K 与 6.5M 的子集关系、5K 的总体（corpus 还是 abstracts）需推断"),
22: ("L1", "44% 的总体明确（cases where the abstract contains evidence）"),
23: ("L2", "0.77 应落在 CI (0.73, 0.81) 内 —— 算术一致性"),
24: ("L1", "p<0.001 直接陈述（阈值）"),
25: ("L1", "值直接陈述"),
26: ("L1", "值直接陈述"),
27: ("L1", "值直接陈述"),
28: ("L1", "值直接陈述"),
}

rows = []
for i, s in enumerate(S, 1):
    lab, why = LABEL.get(i, ("L1", "未说明"))
    rows.append(dict(i=i, topic=s["topic"], label=lab, why=why,
                     sentence=s["sentence"][:200]))

from collections import Counter
c = Counter(r["label"] for r in rows)
valid = len(rows) - c.get("NOISE", 0)
l3 = c.get("L3", 0)
print("=== 标注分布 ===")
for k in ("L1", "L2", "L3", "NOISE"):
    print("  %-6s %d" % (k, c.get(k, 0)))
print()
print("  有效样本（去掉 NOISE）：%d" % valid)
print("  L3 数：%d" % l3)
rate = l3 / valid if valid else 0
print("  base rate = %d/%d = %.1f%%" % (l3, valid, 100 * rate))

# Wilson 95% CI
import math
n = valid
p = rate
z = 1.96
den = 1 + z * z / n
cen = (p + z * z / (2 * n)) / den
half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
lo, hi = max(0, cen - half), min(1, cen + half)
print("  Wilson 95%% CI = [%.1f%%, %.1f%%]" % (100 * lo, 100 * hi))
print()
print("=== 判读 ===")
print("  红队给的门槛：<5%% ⇒ 构造技巧；>20%% ⇒ 框架有现实分量")
print("  实测 %.1f%%（CI [%.1f%%, %.1f%%]）" % (100 * p, 100 * lo, 100 * hi))
if lo > 0.05:
    print("  ⇒ CI 下界 %.1f%% > 5%%：**不能用「构造技巧」解释**" % (100 * lo))
print()
print("=== 逐句 ===")
for r in rows:
    print("  [%02d] %-14s %-6s %s" % (r["i"], r["topic"], r["label"],
                                      r["why"][:60]))

json.dump(dict(rows=rows, dist=dict(c), valid=valid, n_l3=l3,
               base_rate=round(rate, 4),
               ci95=[round(lo, 4), round(hi, 4)],
               annotator="single (author), no second coder, no kappa",
               corpus="5 arXiv papers, source fetched via arxiv.org/e-print"),
          io.open(os.path.join(M, "out", "base_rate_result.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/base_rate_result.json")
