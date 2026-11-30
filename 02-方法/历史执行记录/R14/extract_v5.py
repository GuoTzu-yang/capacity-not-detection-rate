#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v5：55 篇 → 每篇 7 句 ≈ 385 句

与 v4 相同，只改输出文件名（不覆盖 R13 的 186 句结果）。
"""
import gzip
import io
import json
import os
import random
import re
import tarfile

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
                io.open(os.path.join(d, "single.tex"), "wb").write(
                    gzip.decompress(raw))
            except Exception:                      # noqa: BLE001
                return ""
    texts = []
    for root, _dd, fs in os.walk(d):
        for f in sorted(fs):
            if f.endswith(".tex"):
                texts.append(io.open(os.path.join(root, f), encoding="utf-8",
                                     errors="replace").read())
    return "\n".join(texts)


files = sorted(f[:-4] for f in os.listdir(SRC) if f.endswith(".src"))
print("语料文件：%d 篇" % len(files))

pool, per = {}, {}
for aid in files:
    tex = extract_tex(aid)
    if not tex:
        per[aid] = 0
        continue
    t = re.sub(r"\n+", " ", de_tex_v3(tex))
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
    per[aid] = len(uniq)

short = [a for a, n in per.items() if n < 7]
print("合格句总池：%d" % sum(per.values()))
print("不足 7 句：%d 篇（阈值 10 ⇒ %s）"
      % (len(short), "触发" if len(short) >= 10 else "未触发"))
print("  短篇：%s" % short)
print()

random.seed(20261129)
PER = 7
sample = []
for aid in files:
    got = pool.get(aid) or []
    if got:
        sample.extend([(aid, s) for s in random.sample(got, min(PER, len(got)))])

print("抽样：%d 句（目标 %d）" % (len(sample), PER * len(files)))

io.open(os.path.join(M, "out", "base_rate_sample_v5.json"), "w",
        encoding="utf-8", newline="\n").write(json.dumps(
            [dict(i=i, id=a, sentence=s) for i, (a, s) in
             enumerate(sample, 1)], ensure_ascii=False, indent=1))
io.open(os.path.join(M, "out", "v5_extraction.json"), "w",
        encoding="utf-8", newline="\n").write(json.dumps(
            dict(n_papers=len(per), per_paper=per, n_short=len(short),
                 short=short, n_sentences=len(sample), seed=20261129,
                 per_paper_take=PER,
                 falsify_cond3_triggered=(len(short) >= 10)),
            ensure_ascii=False, indent=1))
print("已写 out/base_rate_sample_v5.json 与 out/v5_extraction.json")
