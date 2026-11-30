#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""提取器 v3：在 v2（保住主语）之上，再加表格残留过滤

v2 已把命令换成占位符，于是表格残留变得**可识别**（⟨midrule⟩ / ⟨columnwidth⟩ 等）。
本版用这些占位符做过滤，而不是盲目删内容。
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

CITE = re.compile(r"\\(?:cite|citep|citet|nocite|footcite)\*?"
                  r"(?:\[[^\]]*\])*\{[^{}]*\}")
REF = re.compile(r"\\(?:ref|eqref|autoref|cref|label)\*?\{[^{}]*\}")
ARGCMD = re.compile(r"\\([a-zA-Z]+)\*?(?:\[[^\]]*\])*\{([^{}]*)\}")
NOCMD = re.compile(r"\\([a-zA-Z]+)\*?")
MATHIN = re.compile(r"\$[^$]*\$")
MATHBLK = re.compile(r"\\\[.*?\\\]", re.S)


def de_tex_v3(s):
    s = re.sub(r"(?<!\\)%.*$", "", s, flags=re.M)
    s = MATHBLK.sub(" ⟨math⟩ ", s)
    s = MATHIN.sub(" ⟨math⟩ ", s)
    s = CITE.sub(" ⟨cite⟩ ", s)
    s = REF.sub(" ⟨ref⟩ ", s)
    for _ in range(4):
        s = ARGCMD.sub(r" \2 ", s)
    s = NOCMD.sub(lambda m: " ⟨%s⟩ " % m.group(1), s)
    s = re.sub(r"[{}\\]", " ", s)
    s = re.sub(r"[ \t]+", " ", s)
    return s


def sentences_of(text):
    t = de_tex_v3(text)
    t = re.sub(r"\n+", " ", t)
    out = []
    for p in re.split(r"(?<=[.!?])\s+", t):
        p = p.strip()
        if 60 <= len(p) <= 380:
            out.append(p)
    return out


# ── 表格/排版残留的占位符（v2 让它们可识别）────────────
TABLE_MARK = re.compile(
    r"⟨(?:midrule|toprule|bottomrule|cmidrule|hline|centering|footnotesize|"
    r"small|scriptsize|selectfont|caption|newline|dots|linewidth|"
    r"columnwidth|textwidth|linewidth|tabularx?|subtable|table|figure|"
    r"textwidth|lr|multicolumn|label)\b", re.I)
TABLE_WORD = re.compile(r"\btabularx?\b|\bsubtable\b|\btable\s*\[|\bfigure\s*\[",
                        re.I)
CITEKEY = re.compile(r"\b[a-z]+\d{4}[a-z]*\b")
MODELNAME = re.compile(r"\b\d+x\d+[A-Za-z]|\b[A-Z][a-z]+\d+-?\d*B\b")
UNITWORD = re.compile(r"\b\d+(?:\.\d+)?\s*(?:em|cm|mm|pt|in|ex)\b")
LEADNUM = re.compile(r"^\(?\d\)?[.)]?\s")
COLORWORD = re.compile(r"\b(?:black|white|blue|red|green|lightgreen|gray)\S*\b")


def is_claim(s):
    for pat in (TABLE_MARK, TABLE_WORD, UNITWORD, MODELNAME, COLORWORD):
        if pat.search(s):
            return False
    if LEADNUM.match(s):
        return False
    if CITEKEY.search(s):
        return False
    if "⟨cite⟩" in s and len(s) < 130:
        return False
    if not re.search(r"\d+\.\d+|\d\s*%|%", s):
        return False
    return True


pool = {}
print("=== v3 提取 ===")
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
    print("  %-14s 原始 %4d → 主张 %4d（去重 %4d）"
          % (TOPIC[aid], len(raw), len(kept), len(uniq)))

random.seed(20261129)
PER = 6
sample = []
for aid in TOPIC:
    sample.extend([(aid, s) for s in random.sample(
        pool[aid], min(PER, len(pool[aid])))])

print()
print("=== v3 抽样 %d 句 ===" % len(sample))
for i, (aid, s) in enumerate(sample, 1):
    print()
    print("[%02d] %-14s %s" % (i, TOPIC[aid], s[:260]))

outp = os.path.join(M, "out", "base_rate_sample_v3.json")
json.dump([dict(i=i, id=aid, topic=TOPIC[aid], sentence=s)
           for i, (aid, s) in enumerate(sample, 1)],
          io.open(outp, "w", encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 %s（%d 句）" % (outp, len(sample)))
