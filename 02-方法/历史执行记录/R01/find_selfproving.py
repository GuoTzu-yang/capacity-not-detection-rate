#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""找 _self_proving 的所有定义与调用点"""
import io
import os
import re

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
FILES = ["verify.py", os.path.join("tools", "freeze_paper_numbers.py"),
         "gate.py", "freeze.py"]

for rel in FILES:
    p = os.path.join(M, rel)
    if not os.path.exists(p):
        print("（无 %s）" % rel)
        continue
    t = io.open(p, encoding="utf-8").read()
    defs = [m.start() for m in re.finditer(r"def\s+_self_proving", t)]
    calls = [m.start() for m in re.finditer(r"_self_proving\s*\(", t)]
    print("=== %s：定义 %d 处，出现 %d 处 ===" % (rel, len(defs), len(calls)))
    for c in calls:
        a = max(0, c - 160)
        b = min(len(t), c + 90)
        seg = re.sub(r"\s+", " ", t[a:b])
        kind = "DEF " if any(abs(c - d) < 30 for d in defs) else "CALL"
        print("  [%s] …%s…" % (kind, seg))
    print()
