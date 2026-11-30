#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核实红队的核心指控：paper.py 的单位词是不是 f-string 字面量？

若是，则「23 篇语料的 unit 歧义 = 0」由模板决定，不随样本量变化，
用它证明「现象不存在」是循环论证。
"""
import io
import os
import re

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
p = os.path.join(M, "paper.py")
t = io.open(p, encoding="utf-8").read()
lines = t.split("\n")

print("=== paper.py 行数：%d ===" % len(lines))
print()

# 找含「数量名词」的行，看该名词是在 f-string 字面量里还是在 {...} 里
NOUNS = ["observations", "designs", "predictors", "samples", "variables",
         "tokens", "rounds", "checks", "reports", "cases"]
hits = []
for i, ln in enumerate(lines, 1):
    for n in NOUNS:
        if re.search(r"\b" + n + r"\b", ln):
            # 判断该名词是否落在 {...} 之外（字面量）
            in_brace = False
            depth = 0
            for j, ch in enumerate(ln):
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth = max(0, depth - 1)
                elif ln.startswith(n, j) and depth > 0:
                    in_brace = True
                    break
            hits.append((i, n, "变量{...}内" if in_brace else "**字面量**", ln.strip()[:110]))
            break

print("=== 含数量名词的行（前 20）===")
for i, n, where, txt in hits[:20]:
    print("  L%-5d %-12s %-12s %s" % (i, n, where, txt))
print()
print("  合计 %d 行；其中在字面量里：%d 行；在变量里：%d 行"
      % (len(hits),
         sum(1 for h in hits if "字面量" in h[2]),
         sum(1 for h in hits if "变量" in h[2])))

# 直接看红队点名的行
print()
print("=== 红队点名的行 ===")
for ln_no in (397, 603):
    if ln_no <= len(lines):
        print("  L%-4d %s" % (ln_no, lines[ln_no - 1].strip()[:150]))
