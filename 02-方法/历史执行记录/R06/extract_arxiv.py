#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""解压 arXiv 源码，提取含数字的句子，供 base rate 人工标注

base rate 判据（待标注）：
  一个「含数字的句子」的真值是否**需要 value 之外的信息**（unit / 总体 / 极性）才能判？
    例：'we report 143 untraced tokens' —— 需知道 143 是次数还是个数（unit）
    例：'97.5% agreement' 引用哪个 n（总体）
    例：'no effect was found' 后面跟的数是否被否定（极性）
  反例：'we used 3 models' —— 3 就是 3，无歧义
"""
import gzip
import io
import os
import re
import tarfile

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
SRC = os.path.join(M, "out", "external_corpus")
EXT = os.path.join(M, "out", "external_corpus_extracted")
os.makedirs(EXT, exist_ok=True)

ID2TOPIC = {
    "2406.19276": "VeriScore",
    "2305.14251": "FActScore",
    "2112.12870": "AIS",
    "2210.13777": "SciFact-Open",
    "2004.14974": "FactOrFiction",
}

def extract_one(aid):
    p = os.path.join(SRC, aid + ".src")
    d = os.path.join(EXT, aid)
    os.makedirs(d, exist_ok=True)
    raw = io.open(p, "rb").read()
    # 先试 tar.gz
    try:
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tf:
            for m in tf.getmembers():
                if not m.isfile():
                    continue
                nm = m.name
                if ".." in nm or nm.startswith("/"):
                    continue
                dst = os.path.join(d, nm)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with tf.extractfile(m) as fh:
                    io.open(dst, "wb").write(fh.read())
            return "tar.gz", len(tf.getmembers())
    except Exception:                              # noqa: BLE001
        pass
    # 再试单文件 gzip（多半是单个 .tex）
    try:
        data = gzip.decompress(raw)
        io.open(os.path.join(d, "single.tex"), "wb").write(data)
        return "gz-single", 1
    except Exception as e:                         # noqa: BLE001
        return "FAIL:%s" % str(e)[:40], 0


for aid, topic in ID2TOPIC.items():
    kind, n = extract_one(aid)
    texs = []
    for root, _dd, fs in os.walk(os.path.join(EXT, aid)):
        for f in fs:
            if f.endswith(".tex"):
                fp = os.path.join(root, f)
                texs.append((os.path.getsize(fp), os.path.relpath(fp, EXT)))
    texs.sort(reverse=True)
    print("%-14s %-14s %-10s 成员 %3d 个 .tex 共 %3d，最大 %s (%d B)"
          % (aid, topic, kind, n, len(texs),
             texs[0][1] if texs else "-", texs[0][0] if texs else 0))
