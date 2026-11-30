#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""看 _looks_self_proved 的调用链（load_outputs 里怎么用它）"""
import io
import os
import re

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
t = io.open(os.path.join(M, "verify.py"), encoding="utf-8").read()

i = t.find("def _looks_self_proved")
j = t.find("\ndef ", i + 10)
print("=== _looks_self_proved 全文 ===")
print(t[i:j if j > 0 else i + 1200])
print()

k = t.find("def load_outputs")
l = t.find("\ndef ", k + 10)
print("=== load_outputs 全文（%d 字）===" % (l - k))
print(t[k:l if l > 0 else k + 2000][:2200])
