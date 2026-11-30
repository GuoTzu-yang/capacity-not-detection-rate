#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检测器 v5：阈值改「绝对点 或 相对误差」，解决 5 位有效数字放大问题

四次逻辑 bug 已修（%、跨表、符号、锚定）。这次是精度：
  Ridge(λ=10) 报 -703.9，我用表内 0.00743 算 704.31
  真 base 是 0.0074348…，用真值算 703.8 —— 差来自我只有 5 位有效数字。
  而 704% 的百分比把 5 位精度放大 7 倍。

判错条件改为：绝对差 > 0.3 点 **且** 相对误差 > 2%
（两个条件同时满足才算错，避免把舍入当错误）
"""
import io
import json
import os
import re

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
cfg = json.load(io.open(os.path.join(M, "runs.json"), encoding="utf-8"))

RULE = re.compile(r"\\(?:toprule|midrule|bottomrule|hline|centering|small)\b")
LINE = re.compile(
    r"([A-Za-z][^&]{0,44}?)\s*&\s*(-?\d+(?:\.\d+)?)\s*&\s*"
    r"([+\-]?\d+(?:\.\d+)?)\s*\\%")


def parse_tables(tex):
    out = []
    for m in re.finditer(r"\\begin\{tabular\}(.*?)\\end\{tabular\}", tex, re.S):
        body = RULE.sub(" ", m.group(1))
        header = ""
        hm = re.search(r"Structure[^\\\\]*", body)
        if hm:
            header = re.sub(r"\s+", " ", hm.group(0)).strip()[:50]
        rows = []
        for line in body.split("\\\\"):
            mm = LINE.search(line.replace("\n", " "))
            if mm:
                try:
                    rows.append((mm.group(1).strip(), float(mm.group(2)),
                                 float(mm.group(3))))
                except ValueError:
                    pass
        if len(rows) >= 2:
            out.append((header, rows))
    return out


def is_wrong(shown, calc):
    """绝对差 > 0.3 点 **且** 相对误差 > 2% 才算错"""
    ad = abs(shown - calc)
    rd = ad / max(abs(shown), abs(calc), 1e-9)
    return ad > 0.3 and rd > 0.02


# ── 自检 ────────────────────────────────────────────────
d = os.path.join(M, cfg["heat_sink"]["out"])
tex = io.open(os.path.join(d, "paper.tex"), encoding="utf-8").read()
ok = fail = 0
print("=" * 70)
print("自检：heat_sink 的表（要求 3/3 全过）")
print("=" * 70)
for header, rows in parse_tables(tex):
    base = next((v for nm, v, pct in rows if abs(pct) < 1e-9), None)
    if base is None:
        continue
    for nm, v, pct in rows:
        if abs(pct) < 1e-9:
            continue
        c = (v - base) / base * 100
        bad = is_wrong(pct, c) and is_wrong(pct, -c)
        ok += (not bad)
        fail += bad
        print("    %-22s 报=%-9s 算=%-8.2f %s"
              % (nm[:22], pct, c, "MISMATCH" if bad else "OK"))
print()
if fail:
    print("自检失败 %d 处 —— 不跑全量" % fail)
    raise SystemExit(1)
print("自检通过 %d 处" % ok)
print()

# ── 全量 ────────────────────────────────────────────────
checked = 0
wrong = []
for name, it in cfg.items():
    d = os.path.join(M, it["out"])
    p = os.path.join(d, "paper.tex")
    if not os.path.exists(p):
        continue
    tex = io.open(p, encoding="utf-8").read()
    for header, rows in parse_tables(tex):
        base = next((v for nm, v, pct in rows if abs(pct) < 1e-9), None)
        if base is None or abs(base) < 1e-12:
            continue
        for nm, v, pct in rows:
            if abs(pct) < 1e-9:
                continue
            c = (v - base) / base * 100
            checked += 1
            if is_wrong(pct, c) and is_wrong(pct, -c):
                wrong.append(dict(problem=name, row=nm[:26],
                                  header=header[:40], base=base, value=v,
                                  shown=pct, calc=round(c, 2),
                                  rel=round(abs(pct - c) / max(abs(pct), 1e-9), 3)))

print("=" * 70)
print("全量：可重算 %d，对不上 %d（%.2f%%）"
      % (checked, len(wrong), 100.0 * len(wrong) / max(1, checked)))
print("=" * 70)
by = {}
for w in wrong:
    by.setdefault(w["problem"], []).append(w)
if by:
    for k in sorted(by, key=lambda x: -len(by[x])):
        print("  %-16s %d" % (k, len(by[k])))
    print()
    for w in wrong[:15]:
        print("  %-14s %-22s base=%-9s v=%-9s 报=%-8s 算=%-8s 相对差 %.1f%%"
              % (w["problem"], w["row"], w["base"], w["value"],
                 w["shown"], w["calc"], 100 * w["rel"]))

json.dump(dict(checked=checked, n_wrong=len(wrong), wrong=wrong),
          io.open(os.path.join(M, "out", "phase1_pct_audit.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/phase1_pct_audit.json")
