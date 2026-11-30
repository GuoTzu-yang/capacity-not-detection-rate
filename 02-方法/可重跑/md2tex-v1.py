#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""md2tex.py — 把合并稿 Markdown 转成可编译的 LaTeX。

不追求排版漂亮，只保证：**能编译，且每个数字/符号原样到达 PDF**。
形式细节（字体、页边距、期刊模板）交给 elsarticle.cls。

处理六类（数量来自 tex_ready.py 的实测）：
    1 Unicode 数学符号 → $\\varepsilon$ 等      91 处
    2 上标字符          → $10^{-9}$              14 处
    3 交叉引用 §N       → \\S\\ref{sec:N}          90 处
    4 直引号 "          → ``...''               184 处
    5 破折号 — / –      → --- / --              146 处
    6 **粗** / `code`   → \\textbf{} / \\texttt{}  769 处
    7 Markdown 表格     → tabular                211 行
"""
import io
import re
import sys

SRC = sys.argv[1]
DST = sys.argv[2]

U = {
    "\u03b5": r"$\varepsilon$", "\u2261": r"$\equiv$",
    "\u230a": r"$\lfloor$", "\u230b": r"$\rfloor$",
    "\u03c4": r"$\tau$", "\u2264": r"$\leq$", "\u2265": r"$\geq$",
    "\u2192": r"$\to$", "\u2260": r"$\neq$", "\u00d7": r"$\times$",
    "\u00b7": r"$\cdot$", "\u2212": r"$-$", "\u03ba": r"$\kappa$",
    "\u0394": r"$\Delta$", "\u03c3": r"$\sigma$", "\u2248": r"$\approx$",
    "\u03b1": r"$\alpha$", "\u21d2": r"$\Rightarrow$",
    "\u21d4": r"$\Leftrightarrow$", "\u2208": r"$\in$", "\u2209": r"$\notin$",
    "\u2211": r"$\sum$",
}
SUP = {"\u2079": "9", "\u00b2": "2", "\u00b3": "3", "\u2070": "0",
       "\u00b9": "1", "\u2074": "4", "\u2075": "5", "\u2076": "6",
       "\u2077": "7", "\u2078": "8"}

# 负上标：10⁻⁹ 这种整体转成 $10^{-9}$（第一版把 ⁻ 漏了，拆成 10⁻$^{1}$$^{5}$）
NEG_EXP = re.compile("(\\d+)\u207b([\u2070-\u2079\u00b9]+)")


def fix_neg_exp(t):
    def repl(m):
        exp = "".join(SUP.get(c, c) for c in m.group(2))
        return "$%s^{-%s}$" % (m.group(1), exp)
    return NEG_EXP.sub(repl, t)


SPECIAL = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
           "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
           "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


def esc(s):
    """先抽走代码片段与加粗，转义剩下的特殊字符，再放回。"""
    held = []

    def hold(m, fmt):
        held.append((fmt, m.group(1)))
        return "\x00%d\x00" % (len(held) - 1)

    s = re.sub(r"`([^`]+)`", lambda m: hold(m, "tt"), s)
    s = re.sub(r"\*\*(.+?)\*\*", lambda m: hold(m, "bf"), s)
    # 转义
    for k, v in SPECIAL.items():
        s = s.replace(k, v)
    # 数学符号（转义后再换，避免 $ 被转义）
    for k, v in U.items():
        s = s.replace(k, v)
    # 负上标（必须在普通上标之前，否则 ⁻ 后面的数字已被拆走）
    s = fix_neg_exp(s)
    # 上标
    for k, d in SUP.items():
        s = s.replace(k, "$^{%s}$" % d)
    # 引号
    out, open_q = [], True
    for ch in s:
        if ch == '"':
            out.append("``" if open_q else "''")
            open_q = not open_q
        else:
            out.append(ch)
    s = "".join(out)
    # 破折号
    s = s.replace("\u2014", "---").replace("\u2013", "--")
    # 放回
    def back(m):
        fmt, body = held[int(m.group(1))]
        body = body.replace("\\", r"\textbackslash{}")
        for k, v in SPECIAL.items():
            if k != "\\":
                body = body.replace(k, v)
        # ★ 表格与加粗里的数学符号也要换（第一版漏了这里，残留 44 个）
        for k, v in U.items():
            body = body.replace(k, v)
        body = fix_neg_exp(body)
        for k, d in SUP.items():
            body = body.replace(k, "$^{%s}$" % d)
        body = body.replace("\u2014", "---").replace("\u2013", "--")
        body = re.sub(r"\*([^*]+)\*", lambda mm: r"\\emph{%s}" % mm.group(1), body)
        return (r"\texttt{%s}" if fmt == "tt" else r"\textbf{%s}") % body

    return re.sub("\x00(\\d+)\x00", back, s)


def table(rows):
    """Markdown 表 → tabular。第一行当表头。"""
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    cells = [c for c in cells if not all(re.fullmatch(r":?-{2,}:?", x or "-") for x in c)]
    if not cells:
        return ""
    n = max(len(c) for c in cells)
    cells = [c + [""] * (n - len(c)) for c in cells]
    col = "l" * n
    lines = [r"\begin{table}[htbp]\centering\small",
             r"\begin{tabular}{%s}" % col, r"\toprule"]
    for i, row in enumerate(cells):
        lines.append(" & ".join(esc(x) for x in row) + r" \\")
        if i == 0:
            lines.append(r"\midrule")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return "\n".join(lines)


def main():
    t = io.open(SRC, encoding="utf-8").read()
    out, buf, sec = [], [], 0
    for ln in t.split("\n"):
        if ln.startswith("|"):
            buf.append(ln)
            continue
        if buf:
            out.append(table(buf))
            buf = []
        if ln.startswith("## "):
            sec += 1
            title = ln[3:].strip()
            # 交叉引用需要一个稳定标签：按出现顺序编号
            out.append(r"\section{%s}\label{sec:%d}" % (esc(title), sec))
            out.append(r"\n% 原编号: " + title)
            continue
        if ln.startswith("### "):
            out.append(r"\subsection{%s}" % esc(ln[4:].strip()))
            continue
        if ln.startswith("# "):
            out.append(r"\title{%s}" % esc(ln[2:].strip()))
            continue
        if ln.startswith(">"):
            out.append(r"\begin{quote}" + esc(ln[1:].strip()) + r"\end{quote}")
            continue
        if ln.strip() == "---":
            out.append("")
            continue
        if ln.strip():
            out.append(esc(ln))
        else:
            out.append("")
    if buf:
        out.append(table(buf))

    body = "\n".join(out)
    # §N → \S\ref{sec:N}
    body = re.sub(r"\u00a7(\d+)", lambda m: r"\S\ref{sec:%s}" % m.group(1), body)

    header = r"""\documentclass[preprint,12pt]{elsarticle}
\usepackage{amsmath,amssymb}
\usepackage{booktabs}
\usepackage[hidelinks]{hyperref}
\begin{document}
\sloppy
"""
    io.open(DST, "w", encoding="utf-8", newline="\n").write(header + body + "\n\\end{document}\n")
    print("[out] %s" % DST)
    print("  正文 %d 行 → LaTeX %d 行" % (t.count("\n") + 1, body.count("\n") + 1))
    # 残留检查
    left_u = sum(body.count(c) for c in list(U) + list(SUP))
    left_brace = body.count("**")
    print("  残留 Unicode 数学字符 %d · 残留 ** %d" % (left_u, left_brace))


if __name__ == "__main__":
    main()
