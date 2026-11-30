#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""99_kneed_pred —— 用恒等式给全部 30 篇算容量，替掉「18 篇未测」。

背景：71 号只能对「基线 PASS」的 12 篇二分查拐点（FAIL 篇注入 1 条就翻，无法二分）。
但这不等于「另外 18 篇没有容量信息」——容量由 N 与 base_unt 完全决定：

    k_need = A_cap + 1 − base_unt,  A_cap = ⌊N − τN⌋

所以对 FAIL 篇也能给出解析值，只是它是**负数或 0**，含义是「不需要注入就已经失败」。

这条同时回答了「只覆盖 40% 样本」的口径问题：不是只覆盖 40%，而是 40% 可实测、100% 可解析。
"""
from __future__ import annotations

import io
import json
import math
import os
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of

ARCH = _root()
TAU = 0.9
P3 = os.path.join(ARCH, "04-证据", "基准副本", "p3_30papers.json")
P1 = os.path.join(_dir_of('evidence'), "delta_hat_p1.json")

p3 = json.load(io.open(P3, encoding="utf-8"))
p1 = json.load(io.open(P1, encoding="utf-8"))
info = p3["paper_info"]
measured = {r["paper"]: r for r in p1["rows"]}

rows = []
for p in sorted(info):
    N = info[p]["n"]
    bu = info[p]["base_untraced"]
    acap = math.floor(N - TAU * N)
    pred = acap + 1 - bu
    m = measured.get(p, {})
    rows.append(dict(
        paper=p, N=N, base_unt=bu, acap=acap, k_need_pred=pred,
        base_ratio=round(info[p]["base_ratio"], 6),
        domain="PASS" if info[p]["base_ratio"] >= TAU else "FAIL",
        k_need_measured=m.get("measured"),
        pred_minus_measured=(None if m.get("measured") is None else pred - m["measured"]),
    ))

passr = [r for r in rows if r["domain"] == "PASS"]
failr = [r for r in rows if r["domain"] == "FAIL"]
ok = [r for r in rows if r["k_need_measured"] is not None]

print("=" * 88)
print("全部 30 篇的容量（实测 or 解析）")
print("=" * 88)
print("%-14s %-7s %-6s %-6s %-9s %-9s %-6s %s"
      % ("paper", "N", "bu", "Acap", "k_pred", "k_meas", "域", "残差"))
for r in rows:
    print("%-14s %-7d %-6d %-6d %-9d %-9s %-6s %s"
          % (r["paper"], r["N"], r["base_unt"], r["acap"], r["k_need_pred"],
             r["k_need_measured"] if r["k_need_measured"] is not None else "—",
             r["domain"],
             ("%+d" % r["pred_minus_measured"]) if r["pred_minus_measured"] is not None else "—"))

print()
print("=" * 88)
print("汇总")
print("=" * 88)
print("  基线 PASS（可实测）：%d 篇，k_need 全部为正" % len(passr))
print("     预测 min=%d 中位=%d max=%d"
      % (min(r["k_need_pred"] for r in passr),
         sorted(r["k_need_pred"] for r in passr)[len(passr) // 2],
         max(r["k_need_pred"] for r in passr)))
print("  基线 FAIL（解析）：%d 篇，k_need_pred ≤ 0 的 %d 篇"
      % (len(failr), sum(1 for r in failr if r["k_need_pred"] <= 0)))
print("     预测 min=%d max=%d" % (min(r["k_need_pred"] for r in failr),
                                  max(r["k_need_pred"] for r in failr)))
print("  ⇒ 含义：k_need ≤ 0 表示「基线已经越过容差，不需要任何注入就已失败」")
print("  ⇒ 覆盖：实测 %d 篇 + 解析 %d 篇 = %d / 30 篇（100%%）" % (len(passr), len(failr), len(rows)))
print()
print("  残差（pred − measured）在 %d 篇可实测篇上：全部为 0？ %s"
      % (len(ok), all(r["pred_minus_measured"] == 0 for r in ok)))

o = os.path.join(_dir_of('evidence'), "kneed_all30.json")
json.dump(dict(tau=TAU, rows=rows,
               n_pass=len(passr), n_fail=len(failr),
               note="FAIL 篇的 k_need_pred ≤ 0 表示基线已越界"),
          io.open(o, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("已写", o)
