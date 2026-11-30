#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""destyle.py — 把「数字加粗」与「句中的强调性加粗」去掉，保留定义性加粗。

为什么：
    r26 后被问「排版与语言风格」，我先量了硬指标：
        加粗 5.7 / 千字符（正文 211 次），学术写作常见 3–5
        em-dash 1.2 / 千字符（46 次），英文论文常见 0.3–0.5
    加粗分类：句首 301、句中 144、表格内 212。

    **句中的 144 次里，大量是纯数字加粗**（`0.2245`、`0.6503`、`51 mutations`）。
    学术论文里数字不加粗——那是 blog 语体。**而句首的整句加粗是定义性断言，该留。**

规则（保守版，只删三类）：
    A. 加粗内容**全是数字符号**（数字、. % / 、空格、of、and）→ 去掉加粗，保留文本
    B. 加粗内容 ≤ 2 个词且以数字开头 → 去掉
    C. 其他一律保留

不碰表格行、标题行、代码块。
"""
import io
import os
import re
import sys

D = r"C:\Users\21246\Desktop\model1-audit-archive\05-文档\论文"
FILES = [
    "00-合并稿-摘要与引言.md", "00b-相关工作.md", "01-架构.md",
    "02-证据强度.md", "03-出处三级.md", "04-跨族盲标-两代kappa.md",
    "05-新增三节.md", "06-失效与边界.md", "07-讨论与结论.md",
]

# 全是"数字符号"的加粗内容
NUMERIC = re.compile(r"^[\d\s.,%/×·\-–—()ofand+]+$", re.I)


def is_numeric_bold(s):
    """加粗内容是否只是一个数字/数字短语。"""
    t = s.strip()
    if not t:
        return False
    if NUMERIC.match(t):
        return True
    # 以数字开头且 ≤2 词
    if re.match(r"^[\d.]", t) and len(t.split()) <= 2:
        return True
    return False


def process(text):
    out, removed = [], 0
    in_code = False
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            in_code = not in_code
            out.append(line)
            continue
        if in_code or line.startswith("#") or line.startswith("|"):
            out.append(line)
            continue

        def repl(m):
            nonlocal removed
            inner = m.group(1)
            if is_numeric_bold(inner):
                removed += 1
                return inner
            return m.group(0)

        out.append(re.sub(r"\*\*([^*]+)\*\*", repl, line))
    return "\n".join(out), removed


def main():
    dry = "--apply" not in sys.argv
    total = 0
    for fn in FILES:
        p = os.path.join(D, fn)
        s = io.open(p, encoding="utf-8").read()
        new, n = process(s)
        total += n
        if n:
            print("  %-34s 去掉 %3d 处数字加粗" % (fn, n))
            if not dry:
                io.open(p, "w", encoding="utf-8", newline="\n").write(new)
    print()
    print("合计 %d 处" % total)
    print("模式：%s" % ("预览（加 --apply 才写）" if dry else "已写入"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
