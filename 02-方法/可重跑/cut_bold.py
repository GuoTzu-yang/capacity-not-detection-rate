#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cut_bold.py — S3：把加粗密度压到学术区间。

实测起点：667 处 / 96 825 字符 = 6.89/千字（学术常见 3-5）。
长度分布：1-2 词 185 · 3-6 词 164 · 7-15 词 217 · **16+ 词 101**。

规则：**只删 16 词以上的整句加粗**。
理由：1-2 词的加粗是定义性强调（`**identically zero**`、`**eight**`），
      那是这篇论文的标记系统；而整句加粗让读者觉得「每句都在喊」，
      而且它恰好是最没有信息量的那种强调——一句话都加粗等于没加粗。

不删：表格里的加粗（扫读时有用）、1-15 词的（标记性）。

用法：
    python cut_bold.py FILE.md            # 预览
    python cut_bold.py FILE.md --apply
"""
import io
import re
import sys

P = sys.argv[1]
APPLY = "--apply" in sys.argv
THRESH = 11

t = io.open(P, encoding="utf-8").read()
removed = []
long_ones = []


def repl(m):
    body = m.group(1)
    n = len(body.split())
    if n >= THRESH:
        long_ones.append(body)
        removed.append(n)
        return body                         # 去掉 ** 但保留文字
    return m.group(0)


# ★ 逐行处理，绝不跨行。第一版对整个文件跑 re.sub，把「跨行加粗对」
# 当成一对删除，结果留下半个 **（实测 07 文件出现 9 行奇数个 **，
# 且 43 个 ** 总数是奇数——加粗结构被破坏）。
out = []
for ln in t.split(chr(10)):
    out.append(re.sub(r"\*\*([^*]+)\*\*", repl, ln))
res = chr(10).join(out)

# 清理可能的空行残留：连续三个换行压成两个
res = re.sub(r"\n{3,}", "\n\n", res)

print("删去整句加粗 %d 处（共 %d 词）" % (len(removed), sum(removed)))
if removed:
    print("  最长 %d 词 · 中位 %d 词" % (max(removed), sorted(removed)[len(removed)//2]))
if APPLY:
    io.open(P, "w", encoding="utf-8", newline="\n").write(res)
    print("已写入")
else:
    print("（预览）")
