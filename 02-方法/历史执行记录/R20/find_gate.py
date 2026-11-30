#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 1 · ORACLE-C 前置：门到底「看见了」哪些数字？

千问的 ORACLE-C 定义：
  「独立重抽全文数字集合 N，与门输入清单 V 做差集 → 覆盖缺口清单」

关键：N 与 V 必须**独立**抽。若两者都用 extract_numbers，就是循环。

本脚本先摸清 V（门输入清单）是怎么产生的 —— 不猜，看 verify.py 源码。
"""
import io
import os
import re
import sys

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
sys.path.insert(0, M)
import verify as V                                    # noqa: E402

src = io.open(os.path.join(M, "verify.py"), encoding="utf-8").read()
print("verify.py：%d 行" % src.count("\n"))
print()

print("=" * 78)
print("1) verify.py 里所有函数名（找「门」与「判定」）")
print("=" * 78)
for m in re.finditer(r"^def\s+(\w+)\s*\(([^)]*)\)", src, re.M):
    print("  %-34s (%s)" % (m.group(1), m.group(2)[:60]))

print()
print("=" * 78)
print("2) 找「哪个函数决定一个 token 是否被判定」")
print("=" * 78)
# 关键：门的核心是「溯源 + 阈值」
for kw in ("def chk_numbers", "def check_numbers", "def trace", "def gate",
           "THRESHOLD", "threshold", "unresolved", "n_untraced"):
    for m in re.finditer(re.escape(kw), src):
        a = max(0, m.start() - 120)
        b = min(len(src), m.end() + 200)
        seg = re.sub(r"\s+", " ", src[a:b])
        print("  [%s] …%s…" % (kw, seg[:260]))
        break

print()
print("=" * 78)
print("3) chk_numbers 完整源码（这是门的核心）")
print("=" * 78)
i = src.find("def chk_numbers")
if i < 0:
    # 试别的名字
    for cand in re.findall(r"def (\w*number\w*)\(", src):
        print("  候选：%s" % cand)
    i = src.find("def %s" % (re.findall(r"def (\w*number\w*)\(", src) or
                             ["__none__"])[0])
if i >= 0:
    j = src.find("\ndef ", i + 10)
    print(src[i:j if j > 0 else i + 4000][:4200])
else:
    print("  未找到 chk_numbers")
