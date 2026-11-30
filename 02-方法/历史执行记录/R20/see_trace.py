#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 1：看清 trace / _near / _decimals 的判定语义

必须搞清：
  1. 「门看见」= extract_numbers 的 232 个？还是其中一部分？
  2. 「判定」= traced/untraced 的二分？还是有第三态？
  3. 「整数不判」这个说法在源码里对应什么？
  4. 阈值在哪、吸收怎么发生？
"""
import io
import os
import re
import sys

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
sys.path.insert(0, M)
src = io.open(os.path.join(M, "verify.py"), encoding="utf-8").read()

for fn in ("_decimals", "_written_decimals", "_near", "trace",
           "collect_output_numbers"):
    i = src.find("def %s" % fn)
    if i < 0:
        print("=== %s 未找到 ===" % fn)
        continue
    j = src.find("\ndef ", i + 10)
    body = src[i:j if j > 0 else i + 3000]
    print("=" * 78)
    print(body[:3000])
    print()
