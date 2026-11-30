#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""定死「未链接」的判据，并输出 10 例供人工验证

判据（候选，待人工验证后才定稿）：
  一个「数字 D + 计数名词 N」的表述是**未链接**的，当且仅当：
    ① 正文里存在 "D N" 的表述
    ② 在同一段（或相邻段）里找不到任何 unit 标记词，说明 D 数的是什么单位
       UNIT_MARKERS = occurrence(s) / times / distinct / unique / duplicate(s) /
                      repeat(s) / instance(s) of / per / out of
    ③ 且 N 本身在「可能有两种读法」的名词表里（如 token 可以是次数或个数）

反例（不该判未链接）：
  "84 observations"        ← observation 就是「个」，无第二种读法
  "3 predictors"           ← 同上
  "5 rounds"               ← round 是次数，无第二种读法

正例（该判未链接）：
  "143 untraced tokens"    ← token 可以是「次出现」也可以是「不同 token」

本脚本先只输出候选 + 上下文，**不自动判**；判据能否成立看人工核的 10 例。
"""
import io
import json
import os
import re

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
cfg = json.load(io.open(os.path.join(M, "runs.json"), encoding="utf-8"))

# 可能有两种读法的计数名词（歧义类）
AMBIG = {
    "token", "tokens", "number", "numbers", "value", "values", "entry",
    "entries", "instance", "instances", "occurrence", "occurrences",
    "count", "counts", "case", "cases", "item", "items", "line", "lines",
    "digit", "digits", "character", "characters", "word", "words",
}
# 只有一种读法的（对照组，不该判未链接）
UNAMBIG = {
    "observation", "observations", "predictor", "predictors", "design",
    "designs", "sample", "samples", "round", "rounds", "report", "reports",
    "problem", "problems", "check", "checks", "reviewer", "reviewers",
}
UNIT_MARKERS = re.compile(
    r"\b(?:occurrence|occurrences|times|distinct|unique|duplicate|duplicates|"
    r"repeat|repeats|per|out\s+of|of\s+which|i\.e\.|that\s+is)\b", re.I)

NUM_NOUN = re.compile(r"\b(\d[\d,\.]*)\s+([a-z][a-z\-]{2,})\b")

cands = []
for name, it in cfg.items():
    p = os.path.join(M, it["out"], "paper.tex")
    if not os.path.exists(p):
        continue
    tex = io.open(p, encoding="utf-8").read()
    for m in NUM_NOUN.finditer(tex):
        noun = m.group(2).lower()
        if noun not in AMBIG:
            continue
        a = max(0, m.start() - 300)
        b = min(len(tex), m.end() + 300)
        window = tex[a:b]
        has_marker = bool(UNIT_MARKERS.search(window))
        cands.append(dict(problem=name, text=m.group(0), noun=noun,
                          has_unit_marker=has_marker,
                          ctx=re.sub(r"\s+", " ", window)))

print("=== 歧义类名词的「数字+名词」表述 ===")
print("  总数：%d" % len(cands))
n_marked = sum(1 for c in cands if c["has_unit_marker"])
print("  其中 ±300 字内有 unit 标记：%d" % n_marked)
print("  无标记（候选未链接）：%d" % (len(cands) - n_marked))
print()

print("=== 人工验证样本：无标记的 6 例 + 有标记的 4 例 ===")
nomark = [c for c in cands if not c["has_unit_marker"]][:6]
withmark = [c for c in cands if c["has_unit_marker"]][:4]
for i, c in enumerate(nomark, 1):
    print("[N%d] %-14s %-14s has_marker=%s" % (i, c["problem"], c["text"],
                                               c["has_unit_marker"]))
    print("     …%s…" % c["ctx"][:240])
    print()
for i, c in enumerate(withmark, 1):
    print("[Y%d] %-14s %-14s has_marker=%s" % (i, c["problem"], c["text"],
                                               c["has_unit_marker"]))
    print("     …%s…" % c["ctx"][:240])
    print()

json.dump(cands, io.open(os.path.join(M, "out", "ambiguous-counts.json"), "w",
                         encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print("已写 out/ambiguous-counts.json")
