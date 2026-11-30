#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用真实代码锚点找那个自证判定函数，以及它的调用点"""
import io
import os
import re

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
ANCHOR = 'in ("", "self", "paper", "tex")'

for rel in ("verify.py", "gate.py", "freeze.py",
            os.path.join("tools", "freeze_paper_numbers.py")):
    p = os.path.join(M, rel)
    if not os.path.exists(p):
        continue
    t = io.open(p, encoding="utf-8").read()
    hits = [m.start() for m in re.finditer(re.escape(ANCHOR), t)]
    if not hits:
        continue
    print("=== %s：锚点 %d 处 ===" % (rel, len(hits)))
    for h in hits:
        # 往前找最近的 def
        head = t[:h]
        dm = list(re.finditer(r"\ndef\s+(\w+)\s*\(", head))
        if dm:
            fname = dm[-1].group(1)
            print("  函数名 = %s" % fname)
            # 找调用点
            for m in re.finditer(r"\b" + re.escape(fname) + r"\s*\(", t):
                a = max(0, m.start() - 150)
                b = min(len(t), m.end() + 80)
                seg = re.sub(r"\s+", " ", t[a:b])
                print("    …%s…" % seg)
    print()
