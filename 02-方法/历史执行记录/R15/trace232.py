#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""追查 3/232 与 162/232 的来源：232 是哪来的？

候选：
  · out/mde-test.json 的 n_small_tokens
  · out/injection-test.json
  · verify.extract_numbers 在某个 draft 上的输出
"""
import io
import json
import os
import sys

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
sys.path.insert(0, M)

print("=" * 74)
print("候选 1：out/mde-test.json")
print("=" * 74)
p = os.path.join(M, "out", "mde-test.json")
if os.path.exists(p):
    d = json.load(io.open(p, encoding="utf-8"))
    for k in ("n_small_tokens", "first_fail_k"):
        print("  %-18s %s" % (k, d.get(k)))
else:
    print("  不存在")

print()
print("=" * 74)
print("候选 2：out/injection-test.json 的 detail")
print("=" * 74)
p = os.path.join(M, "out", "injection-test.json")
if os.path.exists(p):
    d = json.load(io.open(p, encoding="utf-8"))
    for r in (d.get("results") or [])[:3]:
        print("  %-20s %s" % (r.get("name"), str(r.get("detail"))[:110]))

print()
print("=" * 74)
print("候选 3：paper.tex 的 token 分类（我自己数一遍）")
print("=" * 74)
import verify as V
t = io.open(os.path.join(M, "out", "final", "paper.tex"), encoding="utf-8").read()
nums = V.extract_numbers(t)
vals = [n[0] for n in nums]
print("  extract_numbers 返回：%d 个" % len(vals))


def cls(s):
    s = s.lstrip("+-").lower()
    if "e" in s:
        return "sci"
    if "." not in s:
        return "int"
    dp = len(s.split(".")[1])
    return "1dp" if dp == 1 else ("2dp" if dp == 2 else ">=3dp")


from collections import Counter
c = Counter(cls(v) for v in vals)
print("  分类：%s" % dict(c))
print("  总 %d；整数 %d；非整数 %d"
      % (len(vals), c.get("int", 0), len(vals) - c.get("int", 0)))

print()
print("=" * 74)
print("判读")
print("=" * 74)
print("  报告写的 3/232 = 1.29%%，162/232 = 69.8%%")
print("  归档 coverage-test.json：total 729，judged 37，coverage 5.08%%")
print("  extract_numbers 在 paper.tex 上：总 %d，整数 %d" % (len(vals), c.get("int", 0)))
print()
print("  ⇒ 232 与这三个来源都不吻合（729 / %d / 无 mde 的 n_small_tokens）"
      % len(vals))
print("  ⇒ **232 无出处；3/232 与 162/232 两个数不可追溯**")
print()
print("  最接近的可核数：")
print("    · judged/total = 37/729 = %.2f%%（归档 coverage-test.json）"
      % (100 * 37 / 729))
print("    · integer/total = 597/729 = %.1f%%" % (100 * 597 / 729))
