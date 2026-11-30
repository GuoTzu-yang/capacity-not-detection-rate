#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R19 步1：归因两个覆盖率口径差 3 倍（232 vs 729）

这是 goal 硬约束 3 的要求：
  「覆盖率只能有一个定义；两个口径若差 3 倍，必须先穷尽差集并锁定唯一口径」

做法：
  1. 用 verify.extract_numbers 跑 paper.tex → 记录每个 token 的值 + 位置
  2. 用作者正则（coverage-test.json 的口径）跑同一文件 → 记录
  3. 求差集：正则里有、extract_numbers 没有的
  4. 按「在 preamble / bibliography / tabular 列宽 / 其他」分类差集
  5. 判定哪一个是「全文数字」的正确口径
"""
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
print("paper.tex：%d 字符，%d 行" % (len(t), t.count("\n")))
print()

# ── 口径 A：extract_numbers ──
print("=" * 78)
print("口径 A：verify.extract_numbers")
print("=" * 78)
na = V.extract_numbers(t)
print("  返回 %d 个" % len(na))
print("  样例（前 6）：%s" % [(x[0], x[1] if len(x) > 1 else None) for x in na[:6]])
print("  元组长度分布：%s" % Counter(len(x) for x in na))

# 尝试拿到位置
has_pos = len(na[0]) if na else 0
print("  元组长度 = %d ⇒ %s" % (has_pos, "有位置" if has_pos > 1 else "无位置"))

# ── 口径 B：作者正则 ──
print()
print("=" * 78)
print("口径 B：作者正则（coverage-test.json 的口径）")
print("=" * 78)
# 复刻 coverage-test 的规则：找所有数字串（含负号/小数点/科学计数）
PAT = re.compile(r"(?<![\w.])[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?(?![\w])")
nb_all = [(m.group(0), m.start()) for m in PAT.finditer(t)]
print("  全文件命中 %d 个（未排除任何区域）" % len(nb_all))

# 排除区域
def mask_ranges(text):
    """返回应排除的字符区间：preamble / bibliography / tabular 列宽"""
    ranges = []
    # preamble：\documentclass 到 \begin{document}
    m1 = re.search(r"\\documentclass.*?\\begin\{document\}", text, re.S)
    if m1:
        ranges.append(("preamble", m1.start(), m1.end()))
    # bibliography
    m2 = re.search(r"\\begin\{thebibliography\}.*?\\end\{thebibliography\}",
                   text, re.S)
    if m2:
        ranges.append(("bibliography", m2.start(), m2.end()))
    m3 = re.search(r"\\bibliography\{[^}]*\}", text)
    if m3:
        ranges.append(("bibliography_cmd", m3.start(), m3.end()))
    # tabular 列宽：p{3cm} / >{\hsize=...} / 0.8\textwidth
    for m in re.finditer(r"\{(?:p|m|b)\{[^}]*\}", text):
        ranges.append(("tabular_colwidth", m.start(), m.end()))
    for m in re.finditer(r"\d+(?:\.\d+)?\\textwidth", text):
        ranges.append(("tabular_colwidth", m.start(), m.end()))
    for m in re.finditer(r"\d+(?:\.\d+)?\\linewidth", text):
        ranges.append(("tabular_colwidth", m.start(), m.end()))
    for m in re.finditer(r"\\hsize\s*=?\s*\d+(?:\.\d+)?", text):
        ranges.append(("tabular_colwidth", m.start(), m.end()))
    return ranges


rg = mask_ranges(t)
print("  排除区间：%s" % Counter(r[0] for r in rg))
print("  区间总数 %d" % len(rg))


def in_ranges(pos, rs):
    for nm, a, b in rs:
        if a <= pos < b:
            return nm
    return None


nb = [(v, p, in_ranges(p, rg)) for v, p in nb_all]
excluded = [x for x in nb if x[2]]
kept = [x for x in nb if not x[2]]
print()
print("  排除后保留 %d 个；被排除 %d 个" % (len(kept), len(excluded)))
print("  排除按类型：%s" % Counter(x[2] for x in excluded))

# ── 差集 ──
print()
print("=" * 78)
print("差集分析：为什么 232 vs 729")
print("=" * 78)
nA = len(na)
nB = len(kept)
print("  口径 A（extract_numbers）：%d" % nA)
print("  口径 B（作者正则，已排除 preamble/bib/colwidth）：%d" % nB)
print("  差：%d（%.2f 倍）" % (nB - nA, nB / nA if nA else 0))

# 值集合比对
setA = Counter(x[0] for x in na)
setB = Counter(v for v, _p, _r in kept)
onlyA = setA - setB
onlyB = setB - setA
print()
print("  只在 A 里的值（前 10）：%s" % list(onlyA.elements())[:10])
print("  只在 B 里的值（前 15）：%s" % list(onlyB.elements())[:15])
print()
print("  ⇒ 两边共有值种类：%d；只 A：%d 种；只 B：%d 种"
      % (len(setA & setB), len(onlyA), len(onlyB)))

# 抽样看只 B 有的东西是什
print()
print("  抽 12 个「只在 B」的原始片段：")
shown = 0
for v, p, _r in kept:
    if v not in setA and shown < 12:
        a = max(0, p - 45)
        b = min(len(t), p + 45)
        ctx = re.sub(r"\s+", " ", t[a:b])
        print("    %-8s …%s…" % (v, ctx))
        shown += 1

# extract_numbers 是否有排除规则
print()
print("=" * 78)
print("extract_numbers 的排除规则（看源码）")
print("=" * 78)
src = io.open(os.path.join(M, "verify.py"), encoding="utf-8").read()
i = src.find("def extract_numbers")
j = src.find("\ndef ", i + 10)
body = src[i:j if j > 0 else i + 3000]
print(body[:2600])
