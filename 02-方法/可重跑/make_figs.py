#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_figs.py — 论文的三张图（英文，figstyle，300 dpi）。

为什么重做：
    原有 fig_arch.png 是**中文图**，插在英文论文里不可接受
    （academic-figures skill 列的三种死法之一）。
    另两张 fig_levels / fig_prov 同样是中文，且正文没引用它们。

三张图各自回答一个审稿人问题：
    fig_capacity   ← Q1「它有什么用」：给出一个可算的数（k_need 1–112）
    fig_two_gates  ← Q3「怎么证明」：同一批缺陷，两个门，0/250 vs 98/98
    fig_layers     ← Q2「凭什么入选」：系统是探针不是主张（四层 + 拒绝回路）

全部英文，Times，无标题（标题归 caption），300 dpi。
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

WS = os.environ.get("AUDITEE_ROOT", r"C:\Users\21246\Documents\deepseek-harness\default-workspace\apmcm2026")
sys.path.insert(0, WS)
try:
    import figstyle as fs
    HAS_FS = True
except Exception as e:  # noqa: BLE001
    print("figstyle 不可用: %s —— 退回裸 matplotlib" % e)
    HAS_FS = False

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
BG = "#F5F5F3"


def save(fig, name):
    """自己落盘（不依赖 fs.save），但保留「出图前查中文」那道防线。"""
    bad = []
    for t in fig.findobj(matplotlib.text.Text):
        s = t.get_text()
        for ch in s:
            if ord(ch) > 127 and ch not in "τ⌊⌋−≥≠±×→·–—":
                bad.append((s[:30], ch))
                break
    if bad:
        plt.close(fig)
        raise SystemExit("图内含非 ASCII 字符，拒绝落盘: %s" % bad[:3])
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, "%s.%s" % (name, ext)),
                    dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  written %s.png / .pdf" % name)


# ══════════════════════════════════════════════════════════
# 图 1：容量分布（回答 Q1）
# ══════════════════════════════════════════════════════════
def fig_capacity():
    k = json.load(io.open(os.path.join(EV, "kneed_all30.json"), encoding="utf-8"))
    rows = [r for r in k["rows"] if r.get("k_need_pred", -1) >= 1]
    rows.sort(key=lambda r: r["k_need_pred"])
    names = [r["paper"] for r in rows]
    vals = [r["k_need_pred"] for r in rows]

    fig, ax = plt.subplots(figsize=(2.95, 2.30))
    y = list(range(len(vals)))
    # 倒序：大值在上，符合「从最难到最易」的读法
    y = y[::-1]
    ax.barh(y, vals, color=BLUE, height=0.64, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=5.4)
    ax.set_xlabel("Defects needed to flip the verdict  ($k_{\\mathrm{need}}$)", fontsize=6.8)
    ax.set_xlim(0, max(vals) * 1.22)
    ax.set_ylim(-0.8, len(vals) - 0.2)
    ax.tick_params(axis="x", labelsize=6.2)
    ax.tick_params(axis="y", length=0, pad=1.5)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.grid(axis="x", color="#DDDDDD", linewidth=0.5, zorder=0)

    # 中位数：虚线 + 标签放在**图的顶部空白**，不压柱子
    import statistics
    med = statistics.median(vals)
    ax.axvline(med, color=RED, linewidth=0.85, linestyle="--", zorder=4)
    ax.text(med, len(vals) + 0.15, "median %d" % med,
            fontsize=5.8, color=RED, ha="center", va="bottom")

    # 说明文字：图下方，不压数据
    ax.text(0.0, -0.235, "The twelve documents this gate certifies as passing.",
            transform=ax.transAxes, ha="left", fontsize=5.6, color=GREY)
    save(fig, "fig_capacity")


# ══════════════════════════════════════════════════════════
# 图 2：两个门（回答 Q3）
# ══════════════════════════════════════════════════════════
def fig_two_gates():
    d = json.load(io.open(os.path.join(EV, "recalc_with_null.json"), encoding="utf-8"))
    pv = d["result"]["pass_valid"]
    n = pv["n"]
    blocked = pv["stages"].get("detected", 0)

    ofi = json.load(io.open(os.path.join(EV, "outcome_family_inject.json"), encoding="utf-8"))
    j8 = ofi["results"]["J8"]

    fig, ax = plt.subplots(figsize=(2.95, 2.10))
    labels = ["Aggregate gate\n(this system)", "Per-item gate\n(J8)"]
    blocks = [blocked, j8["delta"]]
    esc = [n - blocked, j8["injected"] - j8["delta"]]
    x = [0, 1]

    ax.bar(x, blocks, width=0.44, color=GREEN, label="blocked", zorder=3)
    ax.bar(x, esc, width=0.44, bottom=blocks, color=RED, alpha=0.88,
           label="escaped", zorder=3)

    # 数值统一放柱顶上方（0 高的柱子不写字，避免压图例）
    for i, (b, e) in enumerate(zip(blocks, esc)):
        tot = b + e
        ax.text(i, tot * 1.045, "%d / %d" % (b, tot),
                ha="center", va="bottom", fontsize=7.6)
        if b > 0:
            ax.text(i, b * 0.5, "%d" % b, ha="center", va="center",
                    fontsize=7.5, color="white", fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=6.8)
    ax.set_ylabel("Injected defects", fontsize=7)
    ax.set_ylim(0, max(n, j8["injected"]) * 1.32)
    ax.tick_params(axis="y", labelsize=6.3)
    ax.tick_params(axis="x", length=0)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    # 图例：图下方横排，不压数据
    ax.legend(fontsize=6.2, frameon=False, loc="upper center",
              bbox_to_anchor=(0.5, -0.28), ncol=2)
    ax.text(0.0, -0.42, "Same corpus, same defect classes; the gate design differs.",
            transform=ax.transAxes, ha="left", fontsize=5.6, color=GREY)
    save(fig, "fig_two_gates")


# ══════════════════════════════════════════════════════════
# 图 3：四层与拒绝回路（回答 Q2：系统是探针）
# ══════════════════════════════════════════════════════════
def fig_layers():
    fig, ax = plt.subplots(figsize=(2.95, 2.30))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    def box(x, y, w, h, title, sub, fc=BG, ec="#B9B9B9"):
        ax.add_patch(FancyBboxPatch((x, y), w, h,
                                    boxstyle="round,pad=0.6,rounding_size=1.6",
                                    linewidth=0.7, edgecolor=ec, facecolor=fc, zorder=2))
        ax.text(x + w / 2, y + h * 0.62, title, ha="center", va="center",
                fontsize=6.6, color=INK, fontweight="bold")
        ax.text(x + w / 2, y + h * 0.26, sub, ha="center", va="center",
                fontsize=5.5, color=GREY, linespacing=1.35)

    box(3, 66, 42, 24, "Criterion layer", "8 mutation-tested scripts\n51 mutations, 60 samples")
    box(55, 66, 42, 24, "Proof layer", "criterion SHA-256 bound\nverdict regenerable")
    box(3, 34, 42, 24, "View layer", "one model, two renderings\nmd and html from one source")
    box(55, 34, 42, 24, "Ledger layer", "observation, command, output\na refusal also leaves a trace")

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                     mutation_scale=6, linewidth=0.8,
                                     color="#555555", zorder=3))

    arrow(45.5, 78, 54.5, 78)
    arrow(24, 65.5, 24, 58.5)
    arrow(76, 65.5, 76, 58.5)
    arrow(24, 33.5, 36, 24.5)
    arrow(76, 33.5, 64, 24.5)

    # 框加宽到 6..94，因为那行三种触发条件太长，原来 14..86 会溢出
    ax.add_patch(FancyBboxPatch((5, 3.2), 90, 16,
                                boxstyle="round,pad=0.6,rounding_size=1.6",
                                linewidth=1.1, edgecolor=RED, facecolor="#FBF3F2", zorder=2))
    ax.text(50, 14.0, "The refusal loop", ha="center", va="center",
            fontsize=6.8, color=RED, fontweight="bold")
    # 折成两行，避免靠缩字号硬塞
    ax.text(50, 7.6,
            "evidence expired  \u00b7  provenance unresolved\ncriterion file changed by a byte",
            ha="center", va="center", fontsize=5.2, color=GREY, linespacing=1.5)
    save(fig, "fig_layers")


if __name__ == "__main__":
    print("画三张图（英文 / Times / 300 dpi）")
    fig_capacity()
    fig_two_gates()
    fig_layers()
    print("完成，输出到 %s" % OUT)
