#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P2 第一版：23 篇 runs 各自的 (N, pool) → EDC，检验形态分层是否稳定

注意定位：这 23 篇都是 paper.py 生成的，所以这是**模板内稳健性**，
不是外部效度。外部效度需要外部池（MedSci 的 3 条 pipeline 或他人 artifact）。

每篇报：
  N（token 数）、pool 大小、EDC（含跨尺度）、EDC（仅同尺度）、
  以及 int/1dp/2dp/>=3dp 的分层 EDC
"""
import bisect
import io
import json
import os
import sys

M = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(M, "02-方法", "核"))
import numeric_trace as V

RUNS = os.path.join(M, "04-证据", "运行记录")
EPS = 1e-12


def make_has(pool, allow_scale):
    arr = sorted(pool)

    def has(x):
        for sc in ((1.0, 100.0, 0.01) if allow_scale else (1.0,)):
            tgt = x / sc
            i = bisect.bisect_left(arr, tgt)
            for j in (i - 1, i, i + 1):
                if 0 <= j < len(arr) and abs(arr[j] - tgt) <= EPS:
                    return True
        return False
    return has


def edc_for(pool, tokens, allow_scale):
    has = make_has(pool, allow_scale)
    disc = 0
    for a, d in tokens:
        if not has(a):
            continue
        step = 1.0 if d == 0 else 10 ** (-d)
        if not has(a + step) and not has(a - step):
            disc += 1
    return disc / len(tokens) if tokens else 0.0


names = sorted(d for d in os.listdir(RUNS)
               if os.path.isdir(os.path.join(RUNS, d)))
print("runs：%d 个" % len(names))
print()

rows = []
skipped = []
for nm in names:
    d = os.path.join(RUNS, nm)
    tex_p = os.path.join(d, "paper.tex")
    if not os.path.exists(tex_p):
        skipped.append((nm, "no paper.tex"))
        continue
    try:
        t = io.open(tex_p, encoding="utf-8", errors="replace").read()
    except OSError as e:
        skipped.append((nm, "read: " + str(e)[:30]))
        continue
    try:
        outputs = V.load_outputs(d)
        pool = V.collect_output_numbers(outputs)
    except Exception as e:                         # noqa: BLE001
        skipped.append((nm, "pool: " + str(e)[:30]))
        continue
    if not pool:
        skipped.append((nm, "empty pool"))
        continue
    cand = V.extract_numbers(t)
    tokens = []
    for tok, _l in cand:
        try:
            tokens.append((float(tok), V._written_decimals(tok)))
        except ValueError:
            continue
    if not tokens:
        skipped.append((nm, "no tokens"))
        continue

    e_scale = edc_for(pool, tokens, True)
    e_strict = edc_for(pool, tokens, False)
    by = {}
    for a, dd in tokens:
        k = ("int" if dd == 0 else ("1dp" if dd == 1 else
                                   ("2dp" if dd == 2 else ">=3dp")))
        by.setdefault(k, []).append((a, dd))
    layers = {k: (round(edc_for(pool, v, True), 4),
                  round(edc_for(pool, v, False), 4))
              for k, v in by.items()}
    rows.append(dict(run=nm, n=len(tokens), pool=len(pool),
                     edc_scale=round(e_scale, 4),
                     edc_strict=round(e_strict, 4),
                     layers=layers,
                     n_by={k: len(v) for k, v in by.items()}))

print("=" * 96)
print("P2：23 篇 runs 的 EDC（含跨尺度 / 仅同尺度）")
print("=" * 96)
print("  run                   N    pool   EDC(scale)  EDC(strict)   差")
print("  " + "-" * 80)
for r in rows:
    print("  %-20s %4d  %5d   %9.1f%%  %10.1f%%  %+6.1fpp"
          % (r["run"], r["n"], r["pool"], 100 * r["edc_scale"],
             100 * r["edc_strict"],
             100 * (r["edc_strict"] - r["edc_scale"])))

if skipped:
    print()
    print("跳过：%s" % skipped)

print()
print("=" * 96)
print("汇总")
print("=" * 96)
if rows:
    es = [r["edc_scale"] for r in rows]
    et = [r["edc_strict"] for r in rows]
    print("  篇数：%d" % len(rows))
    print("  EDC(scale)  中位 %.1f%%  范围 [%.1f%%, %.1f%%]"
          % (100 * sorted(es)[len(es) // 2], 100 * min(es), 100 * max(es)))
    print("  EDC(strict) 中位 %.1f%%  范围 [%.1f%%, %.1f%%]"
          % (100 * sorted(et)[len(et) // 2], 100 * min(et), 100 * max(et)))
    print()
    d = [r["edc_strict"] - r["edc_scale"] for r in rows]
    pos = sum(1 for x in d if x > 0)
    print("  strict > scale 的篇数：%d/%d" % (pos, len(rows)))
    print("  ⇒ 若绝大多数为正，说明「跨尺度降低判别力」在多篇上稳定")

    print()
    print("=" * 96)
    print("形态分层是否单调（int < 1dp < 2dp < >=3dp）")
    print("=" * 96)
    order = ["int", "1dp", "2dp", ">=3dp"]
    mono = 0
    for r in rows:
        vals = [r["layers"].get(k, (None, None))[0] for k in order]
        vals = [v for v in vals if v is not None]
        ok = all(vals[i] <= vals[i + 1] + 1e-9 for i in range(len(vals) - 1))
        if ok:
            mono += 1
        print("  %-20s %s  %s"
              % (r["run"],
                 " ".join("%5.1f%%" % (100 * v) if v is not None else "  —  "
                          for v in [r["layers"].get(k, (None,))[0]
                                    for k in order]),
                 "✔ 单调" if ok else ""))
    print()
    print("  单调的篇数：%d/%d" % (mono, len(rows)))
    print("  ⇒ K3 判据：≥4/5 篇单调才算模式成立。本文实测 %d/%d"
          % (mono, len(rows)))

json.dump(dict(n_runs=len(rows), rows=rows, skipped=skipped,
               mono=sum(1 for r in rows
                        if all(
                            [(r["layers"].get(order[i], (None,))[0] or 0)
                             <= (r["layers"].get(order[i + 1], (None,))[0] or 0)
                             + 1e-9
                             for i in range(len(order) - 1)
                             if r["layers"].get(order[i]) is not None
                             and r["layers"].get(order[i + 1]) is not None])),
               note="模板内稳健性，非外部效度"),
          io.open(os.path.join(M, "04-证据", "主结果", "p2_22runs.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/p2_22runs.json")
