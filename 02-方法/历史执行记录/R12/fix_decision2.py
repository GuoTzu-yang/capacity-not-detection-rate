#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修最后一处「17 次自我错误日志」→「15 个独立位置」"""
import io
import os
import re

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
p = os.path.join(M, "out", "archive", "rounds", "R12_decision_no_scaleup",
                 "DECISION.md")
t = io.open(p, encoding="utf-8").read()

old = "一条自检流水线的边界 + 17 次自我错误日志 + 3 个工具缺陷"
new = "一条自检流水线的边界 + 15 个独立位置的自我错误日志 + 3 个工具缺陷"
if old in t:
    t = t.replace(old, new)
    io.open(p, "w", encoding="utf-8", newline="\n").write(t)
    print("✔ 已修")
else:
    print("⚠ 未匹配")

print()
print("=== 复核：文件里所有含数字的断言 ===")
for pat, label in ((r"17\s*次", "17 次"),
                   (r"15\s*个独立位置", "15 个独立位置"),
                   (r"15\s*个位置", "15 个位置"),
                   (r"3\s*个工具缺陷", "3 个工具缺陷"),
                   (r"0/5|0\s*/\s*5", "0/5"),
                   (r"1\.3\s*%", "1.3%"),
                   (r"69\.8\s*%|69\.8", "69.8%"),
                   (r"89\.0\s*%|89\.0", "89.0%"),
                   (r"20[–\-]26\s*%", "20-26%"),
                   (r"0\.650|κ\s*=\s*0\.65", "κ=0.650")):
    n = len(re.findall(pat, t))
    print("  %-20s %d 处" % (label, n))
