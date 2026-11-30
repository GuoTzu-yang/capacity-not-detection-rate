#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给 23 个 D_computed token 逐个定位原文上下文

untraced 返回的 context 是空的，所以自己到 paper.tex 里搜 token 原串，
取前后各 90 字。同时列出该题产物文件清单，供下一步核值。
"""
import io
import json
import os
import re
import sys

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
D = os.path.join(M, "out", "d_computed_audit.json")
rows = json.load(io.open(D, encoding="utf-8"))

for i, x in enumerate(rows, 1):
    pd = os.path.join(M, x["dir"])
    tex = io.open(os.path.join(pd, "paper.tex"), encoding="utf-8").read()
    tok = x["token"]
    # 找第一次出现
    idx = tex.find(tok)
    ctx = ""
    if idx >= 0:
        a = max(0, idx - 90)
        b = min(len(tex), idx + len(tok) + 90)
        ctx = re.sub(r"\s+", " ", tex[a:b])
    x["context"] = ctx
    x["pos"] = idx
    # 该目录下的产物
    prods = [f for f in os.listdir(pd)
             if f.endswith((".json", ".csv", ".xlsx"))]
    x["products"] = prods[:8]

io.open(D, "w", encoding="utf-8", newline="\n").write(
    json.dumps(rows, ensure_ascii=False, indent=1) + "\n")

print("=== 23 个 D_computed 的原文上下文 ===\n")
for i, x in enumerate(rows, 1):
    print("[%2d] %-14s %-9s" % (i, x["problem"], x["token"]))
    print("     %s" % (x["context"][:170] or "（原文找不到这个串）"))
    print("     产物：%s" % ", ".join(x["products"][:5]))
    print()
