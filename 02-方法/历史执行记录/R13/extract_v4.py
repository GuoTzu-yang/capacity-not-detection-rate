#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 v2 计划：30 篇语料 → 每篇抽 7 句 → 210 句

复用 R08 的 v3 提取器（保住主语、表格残留可识别、F1/F2/F3 三重过滤）。

同时检验 v2 的可推翻条件 3：
  「≥10 篇抽不出 7 句合格样本 ⇒ 提取器在真实语料上失效」
"""
import gzip
import io
import json
import os
import random
import re
import tarfile
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
SRC = os.path.join(M, "out", "external_corpus")
EXT = os.path.join(M, "out", "external_corpus_extracted")
os.makedirs(EXT, exist_ok=True)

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


TABLE_MARK = re.compile(
    r"⟨(?:midrule|toprule|bottomrule|cmidrule|hline|centering|footnotesize|"
    r"small|scriptsize|selectfont|caption|newline|dots|linewidth|"
    r"columnwidth|textwidth|tabularx?|subtable|table|figure|"
    r"multicolumn|label)\b", re.I)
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


def extract_tex(aid):
    """→ 该篇全部 .tex 文本（已解压则读，否则现解）"""
    d = os.path.join(EXT, aid)
    if not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)
        raw = io.open(os.path.join(SRC, aid + ".src"), "rb").read()
        try:
            with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tf:
                for m in tf.getmembers():
                    if not m.isfile() or ".." in m.name:
                        continue
                    dst = os.path.join(d, m.name)
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    with tf.extractfile(m) as fh:
                        io.open(dst, "wb").write(fh.read())
        except Exception:                          # noqa: BLE001
            try:
                data = gzip.decompress(raw)
                io.open(os.path.join(d, "single.tex"), "wb").write(data)
            except Exception:                      # noqa: BLE001
                return ""
    texts = []
    for root, _dd, fs in os.walk(d):
        for f in sorted(fs):
            if f.endswith(".tex"):
                texts.append(io.open(os.path.join(root, f), encoding="utf-8",
                                     errors="replace").read())
    return "\n".join(texts)


files = [f[:-4] for f in sorted(os.listdir(SRC)) if f.endswith(".src")]
print("语料文件：%d 篇" % len(files))
print()

pool = {}
per_paper = {}
for aid in files:
    tex = extract_tex(aid)
    if not tex:
        per_paper[aid] = 0
        continue
    t = de_tex_v3(tex)
    t = re.sub(r"\n+", " ", t)
    sents = [p.strip() for p in re.split(r"(?<=[.!?])\s+", t)
             if 60 <= len(p.strip()) <= 380 and re.search(r"\d", p)]
    kept = [s for s in sents if is_claim(s)]
    seen, uniq = set(), []
    for s in kept:
        k = s[:70]
        if k in seen:
            continue
        seen.add(k)
        uniq.append(s)
    pool[aid] = uniq
    per_paper[aid] = len(uniq)

print("=== 每篇合格句数 ===")
short = [a for a, n in per_paper.items() if n < 7]
for a, n in sorted(per_paper.items(), key=lambda z: -z[1]):
    flag = "" if n >= 7 else "  ← 不足 7 句"
    print("  %-14s %4d%s" % (a, n, flag))
print()
print("  合格句总数：%d" % sum(per_paper.values()))
print("  不足 7 句的篇数：%d / %d" % (len(short), len(per_paper)))
print()
print("=== 检验 v2 的可推翻条件 3 ===")
print("  阈值：≥10 篇抽不出 7 句 ⇒ 提取器在真实语料上失效")
print("  实测：%d 篇" % len(short))
if len(short) >= 10:
    print("  ⇒ **触发** ⇒ 提取器失效，需退回重做提取")
else:
    print("  ⇒ 未触发（%d < 10）" % len(short))

# 抽样：每篇 7 句，seed 预登记
random.seed(20261129)
PER = 7
sample = []
for aid in files:
    got = pool.get(aid) or []
    take = min(PER, len(got))
    if take:
        sample.extend([(aid, s) for s in random.sample(got, take)])

print()
print("抽样结果：%d 句（目标 210）" % len(sample))

outp = os.path.join(M, "out", "base_rate_sample_v4.json")
json.dump([dict(i=i, id=aid, sentence=s) for i, (aid, s) in
           enumerate(sample, 1)],
          io.open(outp, "w", encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
json.dump(dict(n_papers=len(per_paper), per_paper=per_paper,
               n_short=len(short), short=short,
               n_sentences=len(sample), seed=20261129, per_paper_take=PER,
               falsify_cond3_triggered=(len(short) >= 10)),
          io.open(os.path.join(M, "out", "v4_extraction.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print("已写 out/base_rate_sample_v4.json 与 out/v4_extraction.json")
