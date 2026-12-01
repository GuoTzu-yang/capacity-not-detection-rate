#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tex_ready.py — 投稿最终要 LaTeX。量一下这份 Markdown 要改成 .tex 有多少处要动。

查六类（每一类都是 Markdown 写法在 LaTeX 里会直接报错或变形）：
    1. Unicode 数学符号   ε ≡ ⌊ ⌋ τ ≤ ≥ → ≠ × ·  −  —— LaTeX 要 $\varepsilon$ 等
    2. 上下标             10⁻⁹ ² ³                     —— 要 $10^{-9}$
    3. 交叉引用           §7 / §11.4                    —— 要 \\ref{}
    4. 弯引号             " ... "                       —— 要 ``...''
    5. 破折号             — ——                          —— 要 ---
    6. Markdown 加粗/斜体 **x** *x*                     —— 要 \\textbf{} \\emph{}
"""
import io
import re
import sys

P = sys.argv[1]
t = io.open(P, encoding="utf-8").read()

UNICODE_MATH = {
    "\u03b5": "$\\varepsilon$", "\u2261": "$\\equiv$", "\u230a": "$\\lfloor$",
    "\u230b": "$\\rfloor$", "\u03c4": "$\\tau$", "\u2264": "$\\leq$",
    "\u2265": "$\\geq$", "\u2192": "$\\to$", "\u2260": "$\\neq$",
    "\u00d7": "$\\times$", "\u00b7": "$\\cdot$", "\u2212": "$-$",
    "\u03ba": "$\\kappa$", "\u0394": "$\\Delta$", "\u03c3": "$\\sigma$",
    "\u2248": "$\\approx$", "\u221a": "$\\sqrt{}$", "\u2211": "$\\sum$",
}
SUP = {"\u2079": "9", "\u00b2": "2", "\u00b3": "3", "\u2070": "0",
       "\u00b9": "1", "\u2074": "4", "\u2075": "5", "\u2076": "6",
       "\u2077": "7", "\u2078": "8"}

print("=== 1 Unicode 数学符号 ===")
tot = 0
for ch, tex in UNICODE_MATH.items():
    n = t.count(ch)
    if n:
        name = ch.encode("unicode_escape").decode()
        print("  %-10s %s  %3d 次" % (ch, name, n))
        tot += n
print("  合计 %d 处（每处都要换 %s 形式）" % (tot, "$...$"))

print()
print("=== 2 上标字符 → $10^{-9}$ 形式 ===")
n_sup = sum(t.count(c) for c in SUP)
print("  %d 个上标字符" % n_sup)
for c, d in list(SUP.items())[:6]:
    k = t.count(c)
    if k:
        print("    %s (^%s)  %d 次" % (c, d, k))

print()
print("=== 3 交叉引用 §N ===")
secs = re.findall(r"\u00a7\d+(?:\.\d+)*", t)
print("  %d 处（每处要 \\\\ref{sec:N} 或 \\\\S\\\\ref{}）" % len(secs))
from collections import Counter
for s, c in Counter(secs).most_common(8):
    print("    %-8s %d" % (s, c))

print()
print("=== 4 弯引号 ===")
print('  直引号 "  %d 个' % t.count('"'))
print('  弯引号 \u201c %d 个 / \u201d %d 个' % (t.count("\u201c"), t.count("\u201d")))

print()
print("=== 5 破折号 ===")
print("  em-dash \u2014  %d 次（LaTeX 写 ---）" % t.count("\u2014"))
print("  en-dash \u2013  %d 次（LaTeX 写 --）" % t.count("\u2013"))

print()
print("=== 6 Markdown 标记 ===")
print("  **加粗**  %d 处（LaTeX 写 \\\\textbf{}）" % len(re.findall(r"\*\*[^*]+\*\*", t)))
print("  `代码`    %d 处（LaTeX 写 \\\\texttt{}）" % len(re.findall(r"`[^`]+`", t)))
print("  | 表格 |  %d 行（要改 tabular）" % len([l for l in t.split("\n") if l.startswith("|")]))

print()
print("=== 合计要动的地方 ===")
total_edits = tot + n_sup + len(secs) + len(re.findall(r"\*\*[^*]+\*\*", t)) \
    + len(re.findall(r"`[^`]+`", t)) + t.count("\u2014") + t.count("\u2013")
print("  %d 处" % total_edits)
print()
print("  说明：这些不是错误。它们是「Markdown 稿 → LaTeX 投稿」的转换工作量。")
print("  量它的理由是：如果某个符号出现几百次，手改会出错，该写转换脚本。")
