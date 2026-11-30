#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R19 步1 续：看 extract_numbers 完整排除规则 + 定位 1482/256/729 的真正来源"""
import io
import json
import os
import re
import sys
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
sys.path.insert(0, M)
import verify as V                                    # noqa: E402

TEX = os.path.join(M, "out", "final", "paper.tex")
t = io.open(TEX, encoding="utf-8").read()

print("=" * 78)
print("extract_numbers 完整源码")
print("=" * 78)
src = io.open(os.path.join(M, "verify.py"), encoding="utf-8").read()
i = src.find("def extract_numbers")
j = src.find("\ndef ", i + 10)
print(src[i:j if j > 0 else i + 4000])

print()
print("=" * 78)
print("定位 1482 / 256 / 100.0 在 paper.tex 的哪里")
print("=" * 78)
for want in ("1482", "256", "100.0", "12.2"):
    for m in re.finditer(re.escape(want), t):
        a = max(0, m.start() - 70)
        b = min(len(t), m.end() + 50)
        ctx = re.sub(r"\s+", " ", t[a:b])
        print("  %-8s …%s…" % (want, ctx[:150]))
        break

print()
print("=" * 78)
print("729 到底出自哪个文件？")
print("=" * 78)
for cand in ("out/coverage-test.json",
             "out/archive/rounds/R04_controlled_injection/results/coverage-test.json"):
    p = os.path.join(M, cand)
    if os.path.exists(p):
        d = json.load(io.open(p, encoding="utf-8"))
        print("  %s" % cand)
        print("    total=%s judged=%s coverage=%s" % (d.get("total"),
                                                      d.get("judged"),
                                                      d.get("coverage")))
        print("    mtime=%s" % os.path.getmtime(p))

# 找 R04 当时用的 draft 路径
sd = os.path.join(M, "out", "archive", "scripts", "R04")
for f in sorted(os.listdir(sd)) if os.path.isdir(sd) else []:
    if "cover" in f.lower():
        p = os.path.join(sd, f)
        tt = io.open(p, encoding="utf-8").read()
        print()
        print("=== %s 里引用的文件 ===" % f)
        for m in re.finditer(r"[\"']([^\"']*\.tex)[\"']", tt):
            print("    %s" % m.group(1))

print()
print("=" * 78)
print("当前 paper.tex 的三种口径总表")
print("=" * 78)
nA = len(V.extract_numbers(t))
PAT = re.compile(r"(?<![\w.])[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?(?![\w])")
nB_raw = len(PAT.findall(t))
# 排 preamble
m = re.split(r"(\\begin\{document\})", t, maxsplit=1)
body = m[2] if len(m) == 3 else t
nB_body = len(PAT.findall(body))
print("  ① extract_numbers                    : %d" % nA)
print("  ② 正则·全文（未排除）                 : %d" % nB_raw)
print("  ③ 正则·仅 body（排 preamble）         : %d" % nB_body)
print()
print("  ⇒ 729 与以上三个都不符 ⇒ 它测的不是当前 paper.tex")

# 整数/小数分类（用 extract_numbers 的结果）
def cls(s):
    s2 = s.lstrip("+-").lower()
    if "e" in s2:
        return "sci"
    if "." not in s2:
        return "int"
    return "%ddp" % len(s2.split(".")[1])


na = V.extract_numbers(t)
c = Counter(cls(x[0]) for x in na)
print()
print("  extract_numbers 的分类：%s" % dict(c))
print("  整数 %d/%d = %.1f%%" % (c.get("int", 0), nA,
                               100.0 * c.get("int", 0) / nA))
print("  ≥3dp %d/%d = %.1f%%" % (c.get("3dp", 0) + c.get("4dp", 0)
                                 + c.get("5dp", 0), nA,
                                 100.0 * (c.get("3dp", 0) + c.get("4dp", 0)
                                          + c.get("5dp", 0)) / nA))

# judged：46 是哪来的
print()
print("=" * 78)
print("46 这个「判定数」从哪来")
print("=" * 78)
print("  归档 injection-test.json 的 detail 说「46/46 可溯源」")
print("  ⇒ 46 是**某个 draft 的 token 数**，不是 paper.tex 的 232")
dh = os.path.join(M, "out", "final", "data.json")
if os.path.exists(dh):
    d = json.load(io.open(dh, encoding="utf-8"))
    print("  data.json 的 n_gate_checks = %s" % d.get("n_gate_checks"))
    print("  ⇒ 若 46 对应某个中间版本，需查 R04 脚本里用的 draft 路径")
