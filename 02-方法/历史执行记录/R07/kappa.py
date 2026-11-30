#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对齐两位编码者的标注，算 Cohen's kappa

关键：coder2 拿到的编号 1..19 是**去噪后的顺序**，
而我 base_rate_result.json 里的 i 是**原始抽样序号（1..28，含 NOISE）**。
必须先建映射，否则对比全错。
"""
import io
import json
import os

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
d = json.load(io.open(os.path.join(M, "out", "base_rate_result.json"),
                      encoding="utf-8"))

# 我的标注：原序号 → 标签
mine = {r["i"]: r["label"] for r in d["rows"]}
# 去噪后的顺序（这就是 coder2 看到的 1..19）
valid_order = [r["i"] for r in d["rows"] if r["label"] != "NOISE"]
print("有效样本原始序号：%s" % valid_order)
print("映射：coder2 的 i=k ↔ 原序号 %d..%d" % (valid_order[0], valid_order[-1]))
print()

# coder2 的标注（原样）
C2 = {
1: "L3", 2: "L1", 3: "L3", 4: "L2", 5: "L1", 6: "L3", 7: "L3",
8: "L3", 9: "L3", 10: "L3", 11: "L1", 12: "L1", 13: "L3",
14: "NOISE", 15: "NOISE", 16: "L3", 17: "L1", 18: "L1", 19: "NOISE",
}
C2WHY = {
1: "50%丢弃与99592的计数口径、902/31819的分母均不明",
2: "区间两端点直接给出，查存在即可",
3: "58%的分母是211还是被移除的那批不明",
4: "95+4+1=100，需三者与总量算术一致",
5: "r值直接给出，查该指标值即可",
6: "指标名缺失，71.5%的分母与所指不明",
7: "一致率分母与计算基础不明，口径判不出",
8: "误差率上限的分母集与错误定义不明",
9: "15%的总体是生成次数还是样本不明",
10: "interpretable的判定口径在数值之外",
11: "两值直接给出，查存在即可",
12: "样本量与包含关系直接给出，查数目即可",
13: "44%的分母口径与mismatch判定需数值外信息",
14: "证据句摘录，数字非本文陈述的可核量",
15: "p<0.001是判定阈值规则，非可核量",
16: "一致率算法与spans总体不明",
17: "Fleiss kappa值直接给出，查存在即可",
18: "1.4K为计数约数，直接查claims数",
19: "证据句摘录，HR与CI非本文陈述量",
}

pairs = []
for k, orig in enumerate(valid_order, 1):
    a = mine[orig]
    b = C2[k]
    pairs.append(dict(coder2_i=k, orig_i=orig, mine=a, coder2=b,
                      agree=(a == b), c2_why=C2WHY[k],
                      sent=d["rows"][orig - 1]["sentence"][:110]))

n = len(pairs)
agree = sum(1 for p in pairs if p["agree"])
po = agree / n

from collections import Counter
cat_a = Counter(p["mine"] for p in pairs)
cat_b = Counter(p["coder2"] for p in pairs)
cats = sorted(set(list(cat_a) + list(cat_b)))
pe = sum((cat_a.get(c, 0) / n) * (cat_b.get(c, 0) / n) for c in cats)
kappa = (po - pe) / (1 - pe) if pe < 1 else 0.0

print("=" * 76)
print("两位编码者对比（%d 句）" % n)
print("=" * 76)
print("  观察一致率 po = %d/%d = %.1f%%" % (agree, n, 100 * po))
print("  期望一致率 pe = %.3f" % pe)
print("  Cohen's kappa = %.3f" % kappa)
print()
print("  我的分布   ：%s" % dict(cat_a))
print("  coder2 分布：%s" % dict(cat_b))
print()
print("=== 逐句 ===")
print("  k  原  mine    coder2   一致  理由（coder2）")
for p in pairs:
    print("  %2d  %2d  %-6s  %-7s  %-4s  %s"
          % (p["coder2_i"], p["orig_i"], p["mine"], p["coder2"],
             "✔" if p["agree"] else "✘", p["c2_why"][:34]))

print()
print("=" * 76)
print("判读")
print("=" * 76)
if kappa >= 0.8:
    verdict = "几乎完全一致（κ≥0.8）⇒ base rate 可信"
elif kappa >= 0.6:
    verdict = "实质性一致（κ 0.6-0.8）⇒ base rate 可引用但需报告 κ"
elif kappa >= 0.4:
    verdict = "中等一致（κ 0.4-0.6）⇒ base rate 只能作初步"
elif kappa >= 0.2:
    verdict = "轻微一致（κ 0.2-0.4）⇒ **base rate 不可信**"
else:
    verdict = "几乎无一致（κ<0.2）⇒ **判据本身不可靠，base rate 作废**"
print("  " + verdict)

# 两位各自算 base rate
r_mine = sum(1 for p in pairs if p["mine"] == "L3") / n
r_c2 = sum(1 for p in pairs if p["coder2"] == "L3") / n
print()
print("  我的 base rate      ：%d/%d = %.1f%%" % (
    sum(1 for p in pairs if p["mine"] == "L3"), n, 100 * r_mine))
print("  coder2 的 base rate ：%d/%d = %.1f%%" % (
    sum(1 for p in pairs if p["coder2"] == "L3"), n, 100 * r_c2))
print("  差：%.1f 个百分点" % (100 * abs(r_mine - r_c2)))

json.dump(dict(n=n, po=round(po, 4), pe=round(pe, 4),
               kappa=round(kappa, 4), verdict=verdict,
               mine_dist=dict(cat_a), coder2_dist=dict(cat_b),
               mine_rate=round(r_mine, 4), coder2_rate=round(r_c2, 4),
               pairs=pairs),
          io.open(os.path.join(M, "out", "coder2_kappa.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/coder2_kappa.json")
