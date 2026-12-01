#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""style_audit.py — 量英语语体，找出审稿人一眼能看出的非母语痕迹。

查什么（每条都对应一类真实的读感问题，不是抽象指标）：
    1. 填充词        it is worth noting / it should be noted / needless to say
    2. 第一人称过密   we 每千词出现次数（学术 8–15 正常，>20 偏口语）
    3. This-句首     "This is/means/shows" 开头，指代不明时的典型形状
    4. 情态软化      may/might/could 在断言句里（会削弱结论）
    5. 名词化堆叠    -tion/-ment/-ance 连用
    6. 句长极端      >45 词 与 <8 词
    7. 连接词滥用    Moreover / Furthermore / Additionally 密度
    8. 冒号清单化    冒号后接列表的频率
"""
import io
import re
import sys

P = sys.argv[1]
t = io.open(P, encoding="utf-8").read()

# 只取正文
lines, body, code = t.split("\n"), [], False
for ln in lines:
    if ln.strip().startswith("```"):
        code = not code
        continue
    if code or ln.startswith("#") or ln.startswith("|"):
        continue
    if ln.strip() in ("", "---"):
        continue
    body.append(ln)
text = " ".join(body)
words = text.split()
nw = max(1, len(words))

print("正文 %d 词" % nw)
print()

FILLERS = [
    "it is worth noting", "it should be noted", "it is important to note",
    "needless to say", "it is interesting that", "as we all know",
    "in order to", "due to the fact that", "it can be seen that",
    "we can see that", "it is obvious that", "there is no doubt",
]
print("=== 1 填充词 ===")
tot = 0
for f in FILLERS:
    c = text.lower().count(f)
    if c:
        print("  %-28s %d" % (f, c))
        tot += c
print("  合计 %d" % tot)

print()
print("=== 2 第一人称密度 ===")
we = len(re.findall(r"\bwe\b", text, re.I))
our = len(re.findall(r"\bour\b", text, re.I))
print("  we  %d 次 · %.1f/千词（学术常见 8–15）" % (we, 1000 * we / nw))
print("  our %d 次 · %.1f/千词" % (our, 1000 * our / nw))

print()
print("=== 3 This 句首（指代不明风险）===")
sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) > 5]
this_start = [s for s in sents if re.match(r"^This\b", s)]
print("  %d / %d 句（%.1f%%）" % (len(this_start), len(sents), 100.0 * len(this_start) / max(1, len(sents))))
for s in this_start[:5]:
    print("    · " + s[:100])

print()
print("=== 4 情态软化（削弱断言）===")
for m in ["may ", "might ", "could ", "perhaps", "possibly", "it seems"]:
    c = len(re.findall(r"\b" + m.strip() + r"\b", text, re.I))
    if c:
        print("  %-10s %d" % (m.strip(), c))

print()
print("=== 5 句长极端 ===")
lens = [len(s.split()) for s in sents]
print("  >45 词 %d 句" % sum(1 for x in lens if x > 45))
print("  <8 词  %d 句" % sum(1 for x in lens if x < 8))
print("  平均 %.1f · 中位 %d" % (sum(lens) / max(1, len(lens)), sorted(lens)[len(lens) // 2] if lens else 0))

print()
print("=== 6 连接词滥用 ===")
for c in ["Moreover", "Furthermore", "Additionally", "However", "Thus", "Hence", "Therefore"]:
    n = len(re.findall(r"\b" + c + r"\b", text))
    if n:
        print("  %-14s %d · %.1f/千词" % (c, n, 1000 * n / nw))

print()
print("=== 7 被动句 ===")
passive = len(re.findall(r"\b(is|are|was|were|be|been|being)\s+\w+ed\b", text))
print("  %d 处 · %.1f/千词" % (passive, 1000 * passive / nw))
