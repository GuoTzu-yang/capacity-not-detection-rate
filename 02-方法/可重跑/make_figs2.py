#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_figs2.py — 追加三张图（论文从 3 张到 6 张）。

为什么加：
    原稿只有三张（架构 / 容量 / 两门对照），而核心结果是「五道检查在同一批
    注入上，PASS 域里 detected = 0」—— 这个数字现在只以文字出现。图能一眼看出来。

新图：
    fig_funnel   五阶段逃逸漏斗（全域 vs PASS 域）
    fig_kinds    五种注入类型 × 四种逃逸阶段（堆叠柱）
    fig_criteria 12 项外部判据的拒绝率（排序）
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ARCH = _root()
EV = _dir_of('evidence')
OUT = os.path.join(_dir_of('paper'), "figs")
os.makedirs(OUT, exist_ok=True)

plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["pdf.fonttype"] = 42

INK = "#111111"
GREY = "#6E6E6E"
RED = "#B03A2E"
GREEN = "#1E6B45"
BLUE = "#2C5F8A"
ORANGE = "#C77C2E"
PURPLE = "#6B4E8C"


def save(fig, name):
    bad = []
    for t in fig.findobj(matplotlib.text.Text):
        for ch in t.get_text():
            if ord(ch) > 127 and ch not in "τ⌊⌋−≥≠±×→·–—κ":
                bad.append((t.get_text()[:26], ch))
                break
    if bad:
        plt.close(fig)
        raise SystemExit("图内含非 ASCII 字符: %s" % bad[:3])
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, "%s.%s" % (name, ext)),
                    dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  written %s" % name)


# ══════════════════════════════════════════════
# 图 4：五阶段逃逸漏斗
# ══════════════════════════════════════════════
def fig_funnel():
    o = json.load(io.open(os.path.join(EV, "recalc_with_null.json"), encoding="utf-8"))
    pv = o["result"]["pass_valid"]
    va = o["result"]["valid"]

    stages = ["E_cov", "E_disc", "E_det", "E_abs", "detected"]
    pretty = ["Coverage", "Discrim.", "Detect", "Abstract", "blocked"]
    pv_v = [pv["stages"][k] for k in stages]
    va_v = [va["stages"][k] for k in stages]
    pv_n, va_n = pv["n"], va["n"]

    fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.5), sharey=False)

    for ax, vals, n, title, hi in (
            (axes[0], va_v, va_n, "All valid injections (n=%d)" % va_n, 4),
            (axes[1], pv_v, pv_n, "Injections in the PASS domain (n=%d)" % pv_n, 4)):
        colors = [BLUE] * 4 + [GREEN]
        bars = ax.bar(range(5), vals, color=colors, width=0.66, zorder=3)
        # 最后一根（blocked）在 PASS 域是 0，用红边标出来
        if vals[4] == 0:
            bars[4].set_color(RED)
            bars[4].set_height(0)
            ax.text(4, n * 0.04, "0", ha="center", va="bottom",
                    fontsize=9, color=RED, fontweight="bold")
        ax.set_xticks(range(5))
        ax.set_xticklabels(pretty, fontsize=6.2, rotation=18, ha="right")
        ax.set_title(title, fontsize=7.2, color=INK, pad=4)
        ax.set_ylabel("Injections", fontsize=6.6)
        ax.set_ylim(0, max(max(va_v), max(pv_v)) * 1.22)
        ax.tick_params(axis="y", labelsize=5.8)
        ax.tick_params(axis="x", length=0)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.grid(axis="y", color="#DDDDDD", linewidth=0.45, zorder=0)
        for i, v in enumerate(vals):
            if v > 0:
                ax.text(i, v * 1.03, str(v), ha="center", va="bottom", fontsize=5.8)

    fig.text(0.5, -0.06,
             "Bars are escape routes, not nested stages: a defect leaves by whichever route fires first.",
             ha="center", fontsize=5.6, color=GREY)
    fig.tight_layout()
    save(fig, "fig_funnel")


# ══════════════════════════════════════════════
# 图 5：注入类型 × 逃逸阶段
# ══════════════════════════════════════════════
def fig_kinds():
    o = json.load(io.open(os.path.join(EV, "recalc_with_null.json"), encoding="utf-8"))
    recs = [r for r in o["per_record"] if r.get("stage")]
    kinds = ["fabricated", "unit", "arith", "population", "temporal"]
    stages = ["E_cov", "E_disc", "E_det", "E_abs", "detected"]

    # 列联表
    m = {k: {s: 0 for s in stages} for k in kinds}
    for r in recs:
        k, s = r.get("kind"), r.get("stage")
        if k in m and s in m[k]:
            m[k][s] += 1

    fig, ax = plt.subplots(figsize=(4.4, 2.5))
    x = range(len(kinds))
    bottom = [0] * len(kinds)
    palette = [BLUE, ORANGE, PURPLE, "#8C6239", GREY]
    for si, s in enumerate(stages):
        vals = [m[k][s] for k in kinds]
        col = GREEN if s == "detected" else palette[si]
        ax.bar(x, vals, bottom=bottom, width=0.62, color=col,
               label="blocked" if s == "detected" else s.replace("E_", ""),
               zorder=3)
        bottom = [b + v for b, v in zip(bottom, vals)]

    ax.set_xticks(list(x))
    ax.set_xticklabels(kinds, fontsize=6.2, rotation=14, ha="right")
    ax.set_ylabel("Injections", fontsize=6.8)
    # y 轴上限要覆盖最高柱（fabricated 约 150），否则柱子顶端被裁掉
    ax.set_ylim(0, max(bottom) * 1.10)
    ax.tick_params(axis="y", labelsize=6.0)
    ax.tick_params(axis="x", length=0)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.legend(fontsize=5.4, frameon=False, ncol=3,
              loc="upper center", bbox_to_anchor=(0.5, -0.30))
    ax.grid(axis="y", color="#DDDDDD", linewidth=0.45, zorder=0)
    save(fig, "fig_kinds")


# ══════════════════════════════════════════════
# 图 6：12 项外部判据的拒绝率
# ══════════════════════════════════════════════
def fig_criteria():
    d = json.load(io.open(os.path.join(EV, "external_corpus_judge.json"), encoding="utf-8"))
    pc = d["per_check"]
    rows = []
    for name, v in pc.items():
        j = v.get("judged") or 0
        f = (v.get("fail") or 0) + (v.get("warn") or 0)
        if j > 0:
            rows.append((name, f / j, j, f))
        else:
            rows.append((name, None, 0, 0))
    rows.sort(key=lambda r: (r[1] is None, -(r[1] or 0)))

    names = [r[0] for r in rows]
    rates = [r[1] for r in rows]

    fig, ax = plt.subplots(figsize=(3.6, 2.9))
    y = list(range(len(names)))[::-1]
    for i, (nm, rt, j, f) in zip(y, rows):
        if rt is None:
            ax.barh(i, 0, color=GREY, height=0.6, zorder=3)
            ax.text(0.02, i, "not judged", fontsize=5.0, color=GREY, va="center")
        else:
            col = RED if rt >= 0.999 else (ORANGE if rt > 0.5 else BLUE)
            ax.barh(i, rt, color=col, height=0.6, zorder=3)
            ax.text(rt + 0.02, i, "%.0f%%" % (rt * 100), fontsize=5.2,
                    va="center", color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=5.4)
    ax.set_xlim(0, 1.14)
    ax.set_xlabel("Rejection rate on 34 external papers", fontsize=6.4)
    ax.tick_params(axis="x", labelsize=5.8)
    ax.tick_params(axis="y", length=0, pad=1.5)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.grid(axis="x", color="#DDDDDD", linewidth=0.45, zorder=0)
    ax.axvline(1.0, color=RED, linewidth=0.7, linestyle=":", zorder=4)
    save(fig, "fig_criteria")


if __name__ == "__main__":
    print("追加三张图")
    fig_funnel()
    fig_kinds()
    fig_criteria()
    print("完成")
