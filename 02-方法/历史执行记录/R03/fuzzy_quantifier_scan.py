#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测 A（可表示性约束）的真实覆盖率：正文里有多少数字被模糊量词修饰？

`\val{}` 只能覆盖「精确、可求值」的数字。若正文大量使用
"about 50" / "over 200" / "roughly 3x"，那些数字在语法上无法被占位符替代
（因为量词本身承载了不确定性），A 就覆盖不到它们。

这个数就是 A 的覆盖率上界。
"""
import io
import json
import os
import re

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
cfg = json.load(io.open(os.path.join(M, "runs.json"), encoding="utf-8"))

# 模糊量词 + 数字
FUZZY = re.compile(
    r"\b(?:about|approximately|approx\.?|roughly|around|nearly|almost|"
    r"more\s+than|less\s+than|fewer\s+than|greater\s+than|at\s+least|"
    r"at\s+most|up\s+to|over|under|some|several|a\s+few|dozens?|hundreds?|"
    r"thousands?|order\s+of)\s+([-+]?\d[\d,\.]*(?:\s*(?:%|percent|e[+-]?\d+))?)",
    re.I)
# 后面跟数字的符号形式
SYM = re.compile(r"(?:~|≈|≲|≳)\s*([-+]?\d[\d,\.]*)")

tot_tokens = 0
tot_fuzzy = 0
per = []

for name, it in cfg.items():
    p = os.path.join(M, it["out"], "paper.tex")
    if not os.path.exists(p):
        continue
    tex = io.open(p, encoding="utf-8").read()
    # 复用 corpus 的口径：数字 token 数
    import sys
    sys.path.insert(0, M)
    import verify as V
    n_tok = len(V.extract_numbers(tex))
    f1 = [(m.group(0), m.group(1)) for m in FUZZY.finditer(tex)]
    f2 = [(m.group(0), m.group(1)) for m in SYM.finditer(tex)]
    n_f = len(f1) + len(f2)
    tot_tokens += n_tok
    tot_fuzzy += n_f
    per.append((name, n_tok, n_f, f1[:3] + f2[:3]))

print("=== 被模糊量词修饰的数字 ===")
print("  语料数字 token 总数：%d" % tot_tokens)
print("  其中被模糊量词修饰：%d" % tot_fuzzy)
if tot_tokens:
    print("  占比：%.2f%%" % (100.0 * tot_fuzzy / tot_tokens))
print()
print("=== 逐篇（有模糊量词的才列）===")
for name, n_tok, n_f, ex in sorted(per, key=lambda z: -z[2]):
    if n_f:
        print("  %-16s %3d tok / %2d fuzzy  e.g. %s"
              % (name, n_tok, n_f, ", ".join(repr(e[0][:22]) for e in ex[:2])))

print()
print("=== 这说明什么 ===")
pct = 100.0 * tot_fuzzy / max(1, tot_tokens)
if pct < 1:
    print("  A 的覆盖率上界很高（模糊量词 < 1%），\\val{} 可覆盖绝大部分数字")
elif pct < 5:
    print("  A 可覆盖绝大多数，但需为模糊量词单独设计（如 \\valapprox{a,b}）")
else:
    print("  A 覆盖率不足，模糊量词比例过高，需要重新设计表示")
