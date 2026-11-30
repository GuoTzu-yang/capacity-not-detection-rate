#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 L3 判据写成可二值化的四条谓词，并据此标注 v3 的 27 句

上一轮 κ = 0.224 的根因：L3 的定义是三个形容词（「总体不明／单位不明／极性不明」），
第二位编码者把「句中任何不明」都算 L3，首位只算「核实数值本身所需」。

本版把 L3 定义为**四条可机械检查的谓词**，满足任一即为 L3：
  P1 出现 `X% of Y` 而 Y 是代词/时间词/无先行词（of the time / of them / of these）
  P2 句中存在**两个以上**可作为分母的名词短语，且数值未指明用哪个
  P3 计数名词可有两种读法（次数 vs 不同对象），且句中无线索词
  P4 数值处在否定/条件/对比结构中，真值取决于它被肯定还是否定

L2：只需值之间的算术关系（如 16/81≈20%）
L1：只需值存在
NOISE：不是数字主张，或关键量被占位符替代致不可判
"""
import io
import json
import os
import re

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
S = json.load(io.open(os.path.join(M, "out", "base_rate_sample_v3.json"),
                      encoding="utf-8"))

# 人工标注：(标签, 命中的谓词/理由)
LABEL = {
1:  ("L1", "总体明确：our model's outputs"),
2:  ("L3", "P1：'of the time' 无先行总体"),
3:  ("L1", "两个指标值直接给出"),
4:  ("L1", "值直接给出"),
5:  ("NOISE", "关键量被 ⟨math⟩ 替代，不可判"),
6:  ("L1", "总体明确：outputs from the both models"),
7:  ("L1", "总体明确：entities"),
8:  ("L1", "区间 2--9% 直接给出"),
9:  ("L1", "总体明确：the errors"),
10: ("L1", "值直接给出（up to 17%）"),
11: ("L1", "值直接给出（0.99）"),
12: ("NOISE", "无数值主张（several 是定性词）"),
13: ("NOISE", "新闻引文，非本文陈述的可核量"),
14: ("L3", "P1：'of the time' 无先行总体"),
15: ("L1", "总体明确：the interpretable examples"),
16: ("L3", "P2：6.5M / 500K / 5K 三个候选总体，子集关系未明示"),
17: ("L1", "总体明确：CAPs predicted by more than one system"),
18: ("L2", "只需 16/81≈20% 的算术一致性，总体明确"),
19: ("L1", "值直接给出（10% change）"),
20: ("L3", "P2：14 是 claims 数、50% 的分母是 ECAPs，两者总体不同"),
21: ("L1", "值直接给出（roughly 15%）"),
22: ("L1", "值直接给出（68.5 F1）"),
23: ("L1", "值直接给出（1.4K）"),
24: ("L1", "值直接给出（R0=2.5）"),
25: ("L1", "值直接给出"),
26: ("L1", "值直接给出"),
27: ("L1", "值直接给出"),
}

rows = []
for s in S:
    i = s["i"]
    lab, why = LABEL.get(i, ("L1", "未说明"))
    rows.append(dict(i=i, topic=s["topic"], label=lab, why=why,
                     sentence=s["sentence"]))

from collections import Counter
c = Counter(r["label"] for r in rows)
valid = len(rows) - c.get("NOISE", 0)
l3 = c.get("L3", 0)
rate = l3 / valid if valid else 0

print("=== v3 标注 ===")
for k in ("L1", "L2", "L3", "NOISE"):
    print("  %-6s %d" % (k, c.get(k, 0)))
print()
print("  有效 %d，L3 %d ⇒ base rate = %.1f%%" % (valid, l3, 100 * rate))
print()
print("=== L3 明细（四条谓词）===")
for r in rows:
    if r["label"] == "L3":
        print("  [%02d] %-14s %s" % (r["i"], r["topic"], r["why"]))

# Wilson CI
import math
n, p = valid, rate
z = 1.96
den = 1 + z * z / n
cen = (p + z * z / (2 * n)) / den
half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
lo, hi = max(0, cen - half), min(1, cen + half)
print()
print("  Wilson 95%% CI = [%.1f%%, %.1f%%]" % (100 * lo, 100 * hi))

json.dump(dict(rows=rows, dist=dict(c), valid=valid, n_l3=l3,
               base_rate=round(rate, 4), ci95=[round(lo, 4), round(hi, 4)],
               criteria="P1 代词总体 / P2 多个候选分母 / P3 计数歧义 / P4 极性",
               annotator="coder1 (author), v3 corpus, binary-izable predicates"),
          io.open(os.path.join(M, "out", "base_rate_v3_result.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/base_rate_v3_result.json")

# 剥离标签，供第二编码者
plain = [dict(i=r["i"], topic=r["topic"], sentence=r["sentence"]) for r in rows]
json.dump(plain, io.open(os.path.join(M, "out", "coder2_v3_sentences.json"),
                         "w", encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print("已写 out/coder2_v3_sentences.json（%d 句，无标签）" % len(plain))
leak = [x for x in plain if "label" in x or "why" in x]
print("泄漏检查：%s" % ("✔ 无" if not leak else "**%d 处**" % len(leak)))
