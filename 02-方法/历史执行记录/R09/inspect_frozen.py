#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""弄清冻结数字.json 的条目结构，以及 verify.py 怎么用 path"""
import io
import json
import os
import re

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
D = os.path.join(M, "out", "final")
fz = json.load(io.open(os.path.join(D, "冻结数字.json"), encoding="utf-8"))

print("=== 顶层键 ===")
print(list(fz.keys()))
print()
print("=== 前 3 条完整内容 ===")
for it in (fz.get("items") or [])[:3]:
    print(json.dumps(it, ensure_ascii=False, indent=1))
print()
print("=== 所有出现过的字段名 ===")
keys = set()
for it in fz.get("items") or []:
    keys |= set(it.keys())
print(sorted(keys))
print()
print("=== generated_from 样例（若有）===")
gf = [it.get("generated_from") for it in (fz.get("items") or [])
      if it.get("generated_from")]
print("有 generated_from 的条目：%d / %d" % (
    len(gf), len(fz.get("items") or [])))
for g in gf[:5]:
    print("  %r" % (g,))
print()

# verify.py 怎么用 path
t = io.open(os.path.join(M, "verify.py"), encoding="utf-8").read()
print("=== verify.py 里 'path' 的用法（非 _looks_self_proved 部分）===")
for m in re.finditer(r"\.get\(\s*[\"']path[\"']|\[\s*[\"']path[\"']\s*\]", t):
    a = max(0, m.start() - 180)
    b = min(len(t), m.end() + 140)
    seg = re.sub(r"\s+", " ", t[a:b])
    if "_looks_self_proved" in seg or "self_proved" in seg:
        continue
    print("  …%s…" % seg[:280])
    print()
