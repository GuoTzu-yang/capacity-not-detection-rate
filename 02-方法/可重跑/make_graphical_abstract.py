#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_graphical_abstract.py — JSS graphical abstract（v2）

第一版文字重叠，原因两条：
    ① 字号是按「看着舒服」定的，没按画布算：1328x531 在 300dpi 下只有
       4.43 x 1.77 英寸，1.77 英寸 = 127 pt，所以一行 9pt 字就吃掉 7% 高度。
       一栏里塞四行 9pt 必然叠。
    ② y 坐标给的是「文字基线」，但多行文字的 bbox 是向上长的，我没留够。

v2：字号整体降约 40%，每栏最多三行，行距按 pt 反算。
规范仍按 Elsevier：1328x531 · 300dpi · 比例 2.50 · Times New Roman。
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["pdf.fonttype"] = 42

W, H, DPI = 1328, 531, 300
fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 100)
ax.set_ylim(0, 40)
ax.axis("off")

INK, GREY, RED, GREEN, BG = "#111111", "#767676", "#B03A2E", "#1E6B45", "#F5F5F3"


def box(x, y, w, h):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.3,rounding_size=0.8",
                                linewidth=0.8, edgecolor="#BBBBBB", facecolor=BG, zorder=2))


def arrow(x1, x2, y):
    ax.add_patch(FancyArrowPatch((x1, y), (x2, y), arrowstyle="-|>", mutation_scale=8,
                                 linewidth=1.0, color="#555555", zorder=3))


# 标题
ax.text(50, 36.6, "A threshold gate cannot be moved by a single defect",
        ha="center", va="center", fontsize=9.6, color=INK, weight="bold")

# ── 左栏
box(2.5, 7.2, 27, 25.0)
ax.text(16, 29.6, "1   THE GATE", ha="center", fontsize=6.4, color=GREY, weight="bold")
ax.text(16, 24.8, "traced / N  \u2265  0.9", ha="center", fontsize=8.6, color=INK)
ax.text(16, 18.2, "It passes the document.\nIt does not say\nwhat is inside it.",
        ha="center", va="center", fontsize=6.8, color=INK, linespacing=1.9)
ax.text(16, 11.2, "\"passed\" \u2260 \"nothing wrong\"",
        ha="center", fontsize=6.6, color=RED, style="italic")

# ── 中栏
box(36.5, 7.2, 27, 25.0)
ax.text(50, 29.6, "2   WHAT WE DID", ha="center", fontsize=6.4, color=GREY, weight="bold")
ax.text(50, 24.2, "250 defects", ha="center", fontsize=8.6, color=INK)
ax.text(50, 18.2, "injected into the 12\ndocuments this gate\ncertifies as passing",
        ha="center", va="center", fontsize=6.8, color=INK, linespacing=1.9)
ax.text(50, 10.4, "five defect kinds", ha="center", fontsize=6.6, color=GREY, style="italic")

# ── 右栏
box(70.5, 7.2, 27, 25.0)
ax.text(84, 29.6, "3   THE RESULT", ha="center", fontsize=6.4, color=GREY, weight="bold")
ax.text(84, 25.0, "aggregate gate", ha="center", fontsize=6.8, color=INK)
ax.text(84, 20.8, "0 / 250", ha="center", fontsize=10.4, color=RED, weight="bold")
ax.text(84, 16.0, "per-item gate", ha="center", fontsize=6.8, color=INK)
ax.text(84, 11.8, "98 / 98", ha="center", fontsize=10.4, color=GREEN, weight="bold")

arrow(30.2, 35.9, 19.5)
arrow(64.1, 69.9, 19.5)

# 底部两句
ax.text(50, 4.0,
        "The escape coordinate is identically zero \u2014 not small, not rare: zero.",
        ha="center", fontsize=7.0, color=INK, style="italic")
ax.text(50, 1.3,
        "Same corpus, same defects, two gate designs.",
        ha="center", fontsize=6.0, color=GREY)

out = r"C:\Users\21246\Desktop\model1-audit-archive\05-文档\投稿包\graphical-abstract.png"
fig.savefig(out, dpi=DPI, facecolor="white")
fig.savefig(out.replace(".png", ".pdf"), facecolor="white")
plt.close(fig)
print("written %s" % out)
print("  %dx%d px @ %d dpi · ratio %.2f (spec 2.50) · Times New Roman" % (W, H, DPI, W / H))
