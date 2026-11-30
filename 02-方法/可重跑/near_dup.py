#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""near_dup.py — 找近似重复的句子对。

为什么不用字面重复检测：
    前几轮试过「找字面完全一样的短语」，只找到约 50 词的真实冗余。
    真正的冗余住在「同一个意思换句话说了两遍」里，字面看不出来。

方法：
    句级 5-gram（词级）Jaccard。同一节内跳过（那是正常的衔接），
    只报跨节的相似句对——那才是「同一件事说了两遍」。
"""
import io
import os
import re
import sys
from collections import defaultdict

D = sys.argv[1]
FILES = ["00-合并稿-摘要与引言.md", "00b-相关工作.md", "01-架构.md",
         "02-证据强度.md", "03-出处三级.md", "04-跨族盲标-两代kappa.md",
         "05-新增三节.md", "06-失效与边界.md", "07-讨论与结论.md"]


def sentences(text):
    """粗切句：去 markdown 标记后按 . ! ? 切，保留 12 词以上的。"""
    out = []
    for raw in re.split(r"(?<=[.!?])\s+", text.replace("\n", " ")):
        s = re.sub(r"[*`#|>_$\\{}]", "", raw)
        s = re.sub(r"\s+", " ", s).strip()
        if len(s.split()) >= 12:
            out.append(s)
    return out


def grams(s, n=5):
    w = s.lower().split()
    return set(" ".join(w[i:i + n]) for i in range(len(w) - n + 1))


all_sents = []          # (file, sentence, gramset)
for f in FILES:
    p = os.path.join(D, f)
    if not os.path.exists(p):
        continue
    t = io.open(p, encoding="utf-8").read()
    for s in sentences(t):
        g = grams(s)
        if len(g) >= 5:
            all_sents.append((f, s, g))

print("句子总数（≥12 词）: %d" % len(all_sents))

pairs = []
for i in range(len(all_sents)):
    fi, si, gi = all_sents[i]
    for j in range(i + 1, len(all_sents)):
        fj, sj, gj = all_sents[j]
        if fi == fj:
            continue                      # 同节跳过：衔接句本就相似
        inter = len(gi & gj)
        if not inter:
            continue
        jac = inter / len(gi | gj)
        if jac >= 0.35:
            pairs.append((jac, fi, si, fj, sj))

pairs.sort(key=lambda x: -x[0])
print("跨节相似对（Jaccard ≥ 0.35）: %d" % len(pairs))
print()

# 估算可删词数：每对里较短那句的一半（保守）
saved = 0
for jac, fi, si, fj, sj in pairs[:20]:
    shorter = si if len(si.split()) <= len(sj.split()) else sj
    saved += len(shorter.split()) // 2
    print("J=%.2f" % jac)
    print("  [%s] %s" % (fi[:18], si[:150]))
    print("  [%s] %s" % (fj[:18], sj[:150]))
    print()

print("前 20 对保守估计可省约 %d 词" % saved)
