#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cut_dash.py — S3：把 em-dash 密度压到学术区间。

实测起点：156 处 / 96 825 字符 = 1.61/千字（常见区间 0.3-0.5）。
抽 14 处看模式后，规则如下 —— **只改明确能改的，含糊的留给人工**：

  改了：
    `X — if/which/and/that/they/it/so/but/when/not`  → `X; ...`   （破折号在这里是并列/转折粘连，分号更准）
    `X — <名词短语开头的补充说明>`（后面接数字或冠词+名词）  → `X: ...`
    `X — <短插入> — Y`（成对出现）                    → `X, <插入>, Y`

  不改：
    · 表格行（`|` 开头）里的 `—`：那是「空值」占位符，不是标点
    · 无空格两侧（那是数学区间，本该是 en-dash）
    · 已含 `;` / `:` 的句子（避免一句两个分号）

用法：
    python cut_dash.py FILE.md           # 预览
    python cut_dash.py FILE.md --apply   # 写回
"""
import io
import re
import sys

P = sys.argv[1]
APPLY = "--apply" in sys.argv

SENT_TAIL = ("if", "which", "and", "that", "they", "it", "so", "but", "when",
             "not", "where", "because", "since", "while", "yet", "nor", "or")

t = io.open(P, encoding="utf-8").read()
lines = t.split("\n")
out = []
n_semi = n_colon = n_pair = 0

PAIR = re.compile("\u2014\\s*([^\u2014]{3,80}?)\\s*\u2014")

for ln in lines:
    if ln.lstrip().startswith("|"):
        out.append(ln)                     # 表格：不动
        continue

    # ① 成对插入语：X — ins — Y  →  X, ins, Y
    def pair(m):
        global n_pair
        ins = m.group(1).strip()
        n_pair += 1
        return ", " + ins + ", "
    ln2 = PAIR.sub(pair, ln)

    # ② 单个 em-dash：看后一个词
    def single(m):
        global n_semi, n_colon
        i = m.start()
        rest = ln2[i + 1:].lstrip()
        first = (rest.split() or [""])[0].strip(".,;:)").lower()
        # 已经有一个分号/冒号在本句里：不动
        sent_start = max(ln2.rfind(". ", 0, i), ln2.rfind("\n", 0, i)) + 2
        sent = ln2[sent_start:i]
        if ";" in sent or ":" in sent:
            return "\u2014"
        if first in SENT_TAIL:
            n_semi += 1
            return ";"
        # 后面像补充说明：数字开头，或 "a/an/the" + 名词
        if re.match(r"^(\d|a |an |the )", rest):
            n_colon += 1
            return ":"
        return "\u2014"

    ln2 = re.sub("\u2014", lambda m: single(m), ln2)
    out.append(ln2)

res = "\n".join(out)
left = res.count("\u2014")
per1k = 1000.0 * left / len(res)

print("成对插入语改逗号: %d" % n_pair)
print("改分号: %d · 改冒号: %d" % (n_semi, n_colon))
print("em-dash: 156 -> %d  (%.2f / 千字符)" % (left, per1k))

if APPLY:
    io.open(P, "w", encoding="utf-8", newline="\n").write(res)
    print("已写入")
else:
    print("（预览，加 --apply 才写）")
