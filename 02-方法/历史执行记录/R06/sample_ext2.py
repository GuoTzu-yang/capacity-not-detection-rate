#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""严格提取「数字主张句」，供 base rate 标注

上一版错在分母：抓了大量「含数字的句子」，包括
  · 排版参数（0.5em / 7.5cm / 11.4cm / .3em）
  · 模型名（8x22B / v0.1）
  · 列表编号（(1) (2) (3)）
  · 引用 key（kryscinski2019evaluating）
  · 年份区间（2008–2012）

本版三重过滤：
  F1 句子必须**不含任何 LaTeX 残留**（\\ { } $ ~ 与 \\cmd）
  F2 句子必须不被判为「非主张」：不含单位词（em/cm/pt/mm/in）、
     不含 8x22B 式型号、不以编号开头、不含 cite key 样式词
  F3 数字必须是**被陈述的量**：句子里要有小数或百分号
     （纯整数多为编号、计数方法名、年号，作为「主张」的比率低）
"""
import io
import json
import os
import random
import re

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
EXT = os.path.join(M, "out", "external_corpus_extracted")
TOPIC = {"2406.19276": "VeriScore", "2305.14251": "FActScore",
         "2112.12870": "AIS", "2210.13777": "SciFact-Open",
         "2004.14974": "FactOrFiction"}

CMD = re.compile(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?\{([^{}]*)\}")
CITEKEY = re.compile(r"\b[a-z]+\d{4}[a-z]*\b")
MODELNAME = re.compile(r"\b\d+x\d+[A-Za-z]")
UNITWORD = re.compile(r"\b\d+(?:\.\d+)?\s*(?:em|cm|mm|pt|in|ex)\b")
LEADNUM = re.compile(r"^\(?\d\)?[.)]?\s")

def de_tex(s):
    s = re.sub(r"(?<!\\)%.*$", "", s, flags=re.M)
    for _ in range(3):
        s = CMD.sub(r"\2", s)
    s = re.sub(r"\\[a-zA-Z]+\*?", " ", s)
    s = re.sub(r"[{}$\\]", " ", s)
    s = re.sub(r"[ \t]+", " ", s)
    return s


def is_claim(s):
    """F1/F2/F3 三重过滤"""
    # F1：不得含 LaTeX 残留
    if re.search(r"[\\{}$~]", s):
        return False
    # F2：非主张形态
    if UNITWORD.search(s):
        return False
    if MODELNAME.search(s):
        return False
    if LEADNUM.match(s):
        return False
    if CITEKEY.search(s):
        return False
    # F3：必须有小数或百分号（被陈述的量）
    if not re.search(r"\d+\.\d+|\d\s*%|%", s):
        return False
    return True


def sentences_of(text):
    t = de_tex(text)
    t = re.sub(r"\n+", " ", t)
    out = []
    for p in re.split(r"(?<=[.!?])\s+", t):
        p = p.strip()
        if 50 <= len(p) <= 360:
            out.append(p)
    return out


pool = {}
print("=== 过滤效果 ===")
for aid in TOPIC:
    d = os.path.join(EXT, aid)
    texts = []
    for root, _dd, fs in os.walk(d):
        for f in sorted(fs):
            if f.endswith(".tex"):
                texts.append(io.open(os.path.join(root, f), encoding="utf-8",
                                     errors="replace").read())
    merged = "\n".join(texts)
    raw = [s for s in sentences_of(merged) if re.search(r"\d", s)]
    kept = [s for s in raw if is_claim(s)]
    seen, uniq = set(), []
    for s in kept:
        k = s[:70]
        if k in seen:
            continue
        seen.add(k)
        uniq.append(s)
    pool[aid] = uniq
    print("  %-14s 原始含数字 %4d → 判为数字主张 %4d（去重 %4d）"
          % (TOPIC[aid], len(raw), len(kept), len(uniq)))

random.seed(20261129)
PER = 6
sample = []
for aid in TOPIC:
    sample.extend([(aid, s) for s in random.sample(
        pool[aid], min(PER, len(pool[aid])))])

print()
print("=== 抽样 %d 句 ===" % len(sample))
for i, (aid, s) in enumerate(sample, 1):
    print()
    print("[%02d] %-14s %s" % (i, TOPIC[aid], s[:250]))

outp = os.path.join(M, "out", "base_rate_sample.json")
json.dump([dict(id=aid, topic=TOPIC[aid], sentence=s) for aid, s in sample],
          io.open(outp, "w", encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 %s（%d 句）" % (outp, len(sample)))
