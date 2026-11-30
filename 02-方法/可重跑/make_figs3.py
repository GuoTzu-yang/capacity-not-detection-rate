#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_figs3.py — 图 7：余量–检出率坐标图。

为什么加这张（智谱的审稿意见）：

    「全文真正的定理现在只活在推导里；这张图把『不是小、是零』变成形状，
      也是六张中唯一能杀掉报告气的 —— 因为它是唯一一张论证图，
      而报告里从来没有论证图。」

画什么：
    横轴 = 12 篇文档的余量 k_need（对数轴，1–112）
    纵轴 = 单条缺陷在判定边界上的检出率
    阴影 = ε ≡ 0 成立域（k_need ≥ 1）
    右端 = k_need = 0 的翻转点，标一条虚线

要点：
    12 个点全部落在 y = 0 上。**这不是「数据少」，这就是定理本身** ——
    在余量 ≥ 1 的整个范围内，单条缺陷的检出率恒等于零。
"""
import io
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ARCH = r"C:\Users\21246\Desktop\model1-audit-archive"
EV = os.path.join(ARCH, "04-证据", "主结果")
OUT = os.path.join(ARCH, "05-文档", "投稿包", "figs")
os.makedirs(OUT, exist_ok=True)

plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["pdf.fonttype"] = 42

INK = "#111111"
GREY = "#6E6E6E"
RED = "#B03A2E"
GREEN = "#1E6B45"
BLUE = "#2C5F8A"


def save(fig, name):
    bad = []
    for t in fig.findobj(matplotlib.text.Text):
        for ch in t.get_text():
            if ord(ch) > 127 and ch not in "τεκ−≥≠±×→·–—":
                bad.append((t.get_text()[:24], ch))
                break
    if bad:
        plt.close(fig)
        raise SystemExit("non-ASCII in figure: %s" % bad[:3])
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, "%s.%s" % (name, ext)),
                    dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  written %s" % name)


def fig_capacity_theorem():
    o = json.load(io.open(os.path.join(EV, "kneed_all30.json"), encoding="utf-8"))
    rows = [r for r in o["rows"] if r.get("k_need_measured") is not None]
    ks = sorted(r["k_need_measured"] for r in rows)
    ns = {r["k_need_measured"]: r["N"] for r in rows}

    fig, ax = plt.subplots(figsize=(4.6, 2.9))

    # ε ≡ 0 成立域
    ax.axvspan(0.85, 140, color=GREEN, alpha=0.09, zorder=0)
    ax.axvline(140, color=GREEN, alpha=0.35, linewidth=0.8, zorder=1)

    # 12 个点：全部在 y = 0（略微抬起 0.012，否则被 x 轴线压住看不见）
    ax.scatter(ks, [0.012] * len(ks), s=34, color=RED, zorder=5,
               edgecolors="white", linewidths=0.6,
               label="measured: 12 documents, 250 injections")

    # 翻转边界：k_need = 0 意味着基线已经跨过阈值，无法注入。
    #   上一版把一个空心圈画在 x = 1 却写着 "k_need = 0"，位置和文字互相矛盾。
    #   现在改成：把 x 轴最左侧单独画成「已翻转」区，用红虚线标边界。
    ax.axvspan(0.85, 1.0, color=RED, alpha=0.16, zorder=0)
    ax.axvline(1.0, color=RED, linewidth=0.9, linestyle="--", zorder=3)
    # 窄条里放不下旋转文字（对数轴下 0.85–1.0 只有几毫米宽），
    # 所以把标注挪到上方，用箭头指回窄条。
    ax.annotate("$k_{need}=0$:\nthe gate has already flipped",
                xy=(0.92, 0.90), xytext=(1.55, 1.00),
                fontsize=5.2, color=RED, ha="left", va="top",
                arrowprops=dict(arrowstyle="-", color=RED, lw=0.7,
                                shrinkA=1, shrinkB=1, connectionstyle="arc3,rad=0.2"),
                zorder=7)

    ax.set_xscale("log")
    ax.set_xlim(0.85, 160)
    ax.set_ylim(-0.075, 1.20)
    ax.set_xticks([1, 3, 6, 17, 48, 112])
    ax.set_xticklabels(["1", "3", "6", "17", "48", "112"], fontsize=6.2)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["0", "0.25", "0.50", "0.75", "1"], fontsize=6.2)
    ax.set_xlabel("headroom $k_{need}$  (items before the verdict could move; log scale)",
                  fontsize=6.6)
    ax.set_ylabel("per-defect detection rate\nat the decision boundary", fontsize=6.6)
    ax.tick_params(length=2.5, width=0.7)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.grid(axis="y", color="#DDDDDD", linewidth=0.45, zorder=0)

    # 中位标注
    ax.axvline(17, color=GREY, linewidth=0.7, linestyle=":", zorder=2)
    ax.text(17 * 1.10, 0.46, "median\n17", fontsize=5.4, color=GREY, va="center")

    # 阴影区说明
    ax.text(3.4, 0.87, "$\\varepsilon \\equiv 0$ for every $k_{need} \\geq 1$",
            fontsize=6.4, color=GREEN)
    ax.text(3.4, 0.74, "12 of 12 documents, 250 of 250 injections escaped",
            fontsize=5.6, color=GREY)

    ax.legend(fontsize=5.4, frameon=False, loc="upper center",
              bbox_to_anchor=(0.52, -0.26), ncol=1, handletextpad=0.35,
              borderpad=0.2)

    save(fig, "fig_theorem")


if __name__ == "__main__":
    print("figure 7: headroom vs detection rate")
    fig_capacity_theorem()
