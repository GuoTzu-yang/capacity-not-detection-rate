#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""page_visual_check.py — 逐页视觉检查 paper.pdf。

为什么有这个脚本：
    最初只查了「错误 0 / Overfull 0」，就以为版面没问题。
    结果第 20 页整页只有一张图，其余全空 —— 编译器不会为这个报任何错。
    **这类问题只有看图才能发现。**

三件事：
    1. 每页量「墨迹密度」（非白像素占比），找出接近空白的页
    2. 拼成 4×3 网格总览图，人眼一次看 12 页
    3. 打印每页的图/表数量，找「整页只有一张图」的形态

阈值说明（这个坑踩过）：
    第一版把阈值定在 5%，结果 32 页全被标成「接近空白」——
    因为**正常文字页的墨迹密度本来就是 3–5%**（文字只占页面一小块面积）。
    真正空白的页是 < 1.5%。**阈值定错会把工具变成噪音。**
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw

DEFAULT_PDF = __import__('os').path.join(_paper_dir(), 'paper.pdf')
DPI = 80
THUMB = 300
COLS, ROWS = 4, 3
BLANK_PCT = 1.5      # < 1.5% 才算接近空白


def main():
    pdf = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PDF
    if not os.path.exists(pdf):
        print("找不到 %s" % pdf)
        return 1
    d = os.path.dirname(pdf)
    out = os.path.join(d, "pages_all")
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith(".png"):
            os.remove(os.path.join(out, f))

    r = subprocess.run(["pdftoppm", "-png", "-r", str(DPI), os.path.basename(pdf),
                        os.path.join(out, "p")], cwd=d,
                       capture_output=True, text=True)
    if r.returncode != 0:
        print("pdftoppm 失败: %s" % (r.stderr or "")[:200])
        return 1
    pages = sorted(f for f in os.listdir(out) if f.endswith(".png"))
    print("页数: %d" % len(pages))
    print()

    # ① 墨迹密度 + 图数
    print("=== 逐页：墨迹密度 · 图形块数 ===")
    blanks = []
    for f in pages:
        p = os.path.join(out, f)
        im = Image.open(p).convert("L")
        small = im.resize((100, 130), Image.LANCZOS)
        px = list(small.getdata())
        dark = sum(1 for v in px if v < 200)
        pct = dark * 100.0 / len(px)

        # NO-FIG-HEURISTIC：原来还有一个「这一页有没有图」的判断，
        #   用「行方向深色像素 > 25%」当判据。实测 p-20 明明是柱状图却报
        #   「纯文字」—— 柱子的宽度只占行的一小段，永远到不了 25%。
        #   **不可靠的数字比没有更糟**：读者会据此以为图没进 PDF。
        #   所以删掉，只报墨迹密度 + 生成网格图供人眼判断。
        tag = ""
        if pct < BLANK_PCT:
            tag = "  **接近空白**"
            blanks.append(f)
        print("  %-10s %5.1f%%%s" % (f.replace(".png", ""), pct, tag))
    print()
    if blanks:
        print("**接近空白的页**: %s" % [b.replace(".png", "") for b in blanks])
    else:
        print("没有接近空白的页（阈值 %.1f%%）" % BLANK_PCT)

    # ② 网格总览
    print()
    PER = COLS * ROWS
    for gi in range(0, len(pages), PER):
        batch = pages[gi:gi + PER]
        ims = []
        for f in batch:
            im = Image.open(os.path.join(out, f)).convert("RGB")
            w, h = im.size
            ims.append((f, im.resize((THUMB, int(h * THUMB / w)), Image.LANCZOS)))
        th = max(im.size[1] for _f, im in ims)
        sheet = Image.new("RGB", (COLS * THUMB, ROWS * (th + 16)), "white")
        dr = ImageDraw.Draw(sheet)
        for k, (f, im) in enumerate(ims):
            c, rr = k % COLS, k // COLS
            x, y = c * THUMB, rr * (th + 16)
            sheet.paste(im, (x, y))
            dr.rectangle([x, y, x + THUMB - 1, y + im.size[1]], outline=(190, 190, 190))
            dr.text((x + 4, y + im.size[1] + 2), f.replace(".png", ""), fill=(0, 0, 0))
        sp = os.path.join(d, "sheet_%02d.png" % (gi // PER + 1))
        sheet.save(sp)
        print("  网格 %s" % os.path.basename(sp))

    print()
    print("**打开网格图逐张看**，机器只负责把可疑页指出来。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
