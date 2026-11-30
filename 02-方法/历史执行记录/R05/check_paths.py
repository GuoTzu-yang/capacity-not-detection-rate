#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""查现有 冻结数字.json 的 path 字段分布，确认加严后不会误伤"""
import io
import json
import os
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
D = os.path.join(M, "out", "final")
fz = json.load(io.open(os.path.join(D, "冻结数字.json"), encoding="utf-8"))
items = fz.get("items") or []
print("条目数：%d" % len(items))

paths = [str((it or {}).get("path") or "") for it in items]
c = Counter(paths)
print("不同 path 值：%d 个" % len(c))
print()
print("=== top 12 ===")
for k, v in c.most_common(12):
    exists = ""
    if k:
        cand = k if os.path.isabs(k) else os.path.join(D, k)
        exists = "存在" if os.path.exists(cand) else "**不存在**"
    else:
        exists = "（空）"
    print("  %-42s %4d  %s" % (k[:42], v, exists))

n_empty = sum(1 for p in paths if not p.strip())
n_selfish = sum(1 for p in paths
                if p.strip().lower() in ("self", "paper", "tex"))
n_real = 0
for p in paths:
    if not p.strip() or p.strip().lower() in ("self", "paper", "tex"):
        continue
    cand = p if os.path.isabs(p) else os.path.join(D, p)
    if os.path.exists(cand):
        n_real += 1
print()
print("=== 汇总 ===")
print("  空 path        : %d" % n_empty)
print("  self/paper/tex : %d" % n_selfish)
print("  指向真实文件   : %d" % n_real)
print("  其他（不存在） : %d" % (len(paths) - n_empty - n_selfish - n_real))
print()
print("判读：加严后（要求至少一条 path 指向真实文件），")
print("  %s" % ("有真实文件 ⇒ 不误伤 ✔" if n_real > 0
               else "**没有任何真实文件 ⇒ 会误伤，必须先修冻结表的 path**"))
