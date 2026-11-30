#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D 第三版：E1/E2 的 value 与 key 都完全相同，只在 unit 上不同

前两版的问题：
  v1 命题太强（「文本内不可判定」）→ 被「让检查器读证据」反驳
  v2 构造不干净（E1 有 distinct key，E2 没有）→ P2 被值级检查器破解

本版：E1 与 E2 的 evidence 字典**逐键逐值相同**，唯一差别在另一层的 META。
这样任何只读 evidence 的检查器都必然给出相同判定，P2 无从破解。
"""
import io
import json
import os
import re

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
OUT = os.path.join(M, "out", "indistinguishable-pair.json")

TEXT = "leaves 5690 tokens with 143 untraced tokens."

# 值完全相同、键完全相同 —— 这是不可分的基础
EVIDENCE = {"corpus.tokens":   {"value": 5690},
            "corpus.untraced": {"value": 143}}

# 差别只在这一层：语义元数据
META1 = {"corpus.untraced": {"unit": "occurrence", "distinct": 68}}
META2 = {"corpus.untraced": {"unit": "distinct",   "distinct": 143}}


def value_level_checker(text, evidence):
    """只读 (key, value) 的检查器。同 verify.py / gate.numbers 的接口。"""
    nums = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,\.]*", text)]
    values = {v["value"] for v in evidence.values()}
    reasons = []
    missing = [n for n in nums if n not in values]
    if missing:
        reasons.append("数字不在证据里: %s" % missing)
    for p in [float(x) for x in re.findall(r"(\d+\.?\d*)\s*\\?%", text)]:
        best = min((abs(p - 100.0 * n / d) for n in nums for d in nums
                    if d != n and d > 0), default=None)
        if best is not None and best > 0.1:
            reasons.append("百分比 %s 与文本内两数之商不符" % p)
    return ("PASS" if not reasons else "FAIL"), reasons


# 四层叠加的值级检查器（全都不看 META）
def extra_checks(text, evidence):
    out = []
    nums = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,\.]*", text)]
    unused = [k for k, v in evidence.items() if v["value"] not in nums]
    if unused:
        out.append("未被引用的键: %s" % unused)
    dup = len(nums) != len(set(nums))
    if dup:
        out.append("文本内有重复数字")
    if sum(nums) == 0:
        out.append("数字全为零")
    return ("PASS" if not out else "FAIL"), out


def truth(meta):
    """真值：句子说 '143 untraced tokens'，读者读成 143 个对象。
       unit=occurrence 且 distinct=68 ⇒ 措辞误导（143 次 ≠ 143 个）⇒ BROKEN
       unit=distinct 且 distinct=143 ⇒ 措辞正确 ⇒ OK"""
    u = meta["corpus.untraced"]
    return "OK" if u["unit"] == "distinct" and u["distinct"] == 143 else "BROKEN"


UNIT_WORD = {"occurrence": "occurrences", "distinct": "distinct tokens"}
def render_A(evidence, meta):
    """A 方案：unit 决定措辞，文本里没有裸数字可写"""
    u = meta["corpus.untraced"]
    return ("leaves %d tokens with %d untraced %s."
            % (evidence["corpus.tokens"]["value"],
               evidence["corpus.untraced"]["value"], UNIT_WORD[u["unit"]]))


print("=" * 78)
print("D v3：E1/E2 的 evidence 完全相同，差别只在 META")
print("=" * 78)
print("T = %r" % TEXT)
print()
print("E1 = E2 = %s   （逐键逐值相同）" % {k: v["value"] for k, v in EVIDENCE.items()})
print("META1 = %s" % META1["corpus.untraced"])
print("META2 = %s" % META2["corpus.untraced"])
print()
print("真值：E1 → %s    E2 → %s      ← 靠 META 可分，不靠 value" % (truth(META1), truth(META2)))
print()

v1, r1 = value_level_checker(TEXT, EVIDENCE)
v2, r2 = value_level_checker(TEXT, EVIDENCE)
p1 = (v1 == v2 and r1 == r2)
print("值级检查器（同一份 evidence，故必然相同）：%s %s" % (v1, r1 or ""))

a1, ar1 = extra_checks(TEXT, EVIDENCE)
a2, ar2 = extra_checks(TEXT, EVIDENCE)
p2 = (a1 == a2 and ar1 == ar2)
print("叠加四层值级检查后：%s %s" % (a1, ar1 or ""))
print()
print("  [P1] 不可分对成立（同一文本 + 同值证据，两种真值）？%s"
      % ("是" if truth(META1) != truth(META2) and p1 else "否"))
print("  [P2] 加值级检查器无效（判定不变）？%s" % ("是" if p2 else "否"))

t1 = render_A(EVIDENCE, META1)
t2 = render_A(EVIDENCE, META2)
p3 = t1 != t2
print("  [P3] A 方案渲染：E1 → %r" % t1)
print("                    E2 → %r" % t2)
print("       两份不同？%s" % ("是 ⇒ 改表示有效" if p3 else "否"))

BAD = "leaves 5690 tokens with 143 untraced (4.5\\%)."
v3, r3 = value_level_checker(BAD, EVIDENCE)
print()
print("[对照] 对算术错：%s %s" % (v3, r3 or ""))
print("       ⇒ 检查器非失能，只是接口拿不到 META")

uc = json.load(io.open(os.path.join(M, "out", "untraced_corpus.json"),
                       encoding="utf-8"))
keys = set()
for it in uc:
    keys |= set(it.keys())
print()
print("[现实] untraced_corpus.json 字段：%s" % sorted(keys))
print("       含 unit？%s" % ("是" if any("unit" in k for k in keys) else "否 ⇒ P1 正是现状"))

res = dict(
    proposition={
        "P1": "存在同一段文本与同一份值级证据，在两种语义元数据下真值不同（一个断裂一个不断裂），而任何只读值的检查器给出相同判定",
        "P2": "对 P1 的对子，叠加任意多层值级检查都不改变判定",
        "P3": "若表示由 unit 决定措辞，则两份元数据渲染出不同文本，判定可分",
    },
    text=TEXT, evidence=EVIDENCE, META1=META1, META2=META2,
    truth={"E1": truth(META1), "E2": truth(META2)},
    P1=p1, P2=p2, P3=p3,
    rendered={"E1": t1, "E2": t2},
    negative_control=[v3, r3],
    real_corpus_fields=sorted(keys),
    real_corpus_has_unit=any("unit" in k for k in keys),
)
json.dump(res, io.open(OUT, "w", encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 %s" % OUT)
