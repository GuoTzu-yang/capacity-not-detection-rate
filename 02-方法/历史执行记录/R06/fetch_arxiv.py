#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 arXiv 取 LaTeX 源码，建立「非自选语料」

base rate 的问题：多少句子的真值由 unit / 总体 / 极性决定？
若 <5% ⇒ 整篇文章是构造技巧；若 >20% ⇒ 框架有现实分量。
这必须用**别人的论文**测，不能用自己的 23 篇（那是我造的）或自己的稿子。

arXiv 源码：https://arxiv.org/e-print/<id>  （tar.gz 或 zip 或单文件）
"""
import io
import os
import sys
import urllib.error
import urllib.request

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
OUT = os.path.join(M, "out", "external_corpus")
os.makedirs(OUT, exist_ok=True)

# 选有大量数字的实证论文（都是我引过或相关领域的）
IDS = [
    "2406.19276",   # VeriScore
    "2305.14251",   # FActScore
    "2112.12870",   # AIS
    "2210.13777",   # SciFact-Open
    "2004.14974",   # Fact or Fiction
]

UA = "Mozilla/5.0 (compatible; research-fetch/1.0)"
for aid in IDS:
    url = "https://arxiv.org/e-print/" + aid
    dst = os.path.join(OUT, aid + ".src")
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        print("  已有 %-14s %8d B" % (aid, os.path.getsize(dst)))
        continue
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        io.open(dst, "wb").write(data)
        print("  ✔ %-14s %8d B  magic=%r" % (aid, len(data), data[:4]))
    except (urllib.error.URLError, urllib.error.HTTPError, OSError) as e:
        print("  ✘ %-14s %s" % (aid, str(e)[:70]))

print()
print("已下载到 %s" % OUT)
for f in sorted(os.listdir(OUT)):
    print("  %-20s %8d B" % (f, os.path.getsize(os.path.join(OUT, f))))
