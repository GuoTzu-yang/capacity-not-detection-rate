#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""selfplag_check.py — 量本文与「被审计系统的既有文档」的 n-gram 重合。

为什么：
    objective 要求「避免查重和抄袭」。对这篇稿子，最现实的风险不是抄别人的论文，
    而是**从项目自己的中文主文改写时大段照搬**——那在期刊那里叫 self-plagiarism，
    而且 JSS 的 declaration 明确要求「未在别处发表过」。

    本文与项目文档的关系是「引用被审计系统的随附文档」，**引用要标明，照搬不行**。

做法：
    把合并稿与项目主文都归一（去标点、小写、压空白），切成 8-gram，
    算合并稿里有多少 8-gram 也出现在主文里。然后列出最长的重合片段。
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import os
import re
import sys

ARCH = _root()
PROJ = os.environ.get("AUDITEE_ROOT", r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch")
PAPER = os.path.join(_dir_of('paper_src'), "合并稿-全文.md")
SOURCES = [
    ("项目主文", os.path.join(PROJ, "平台", "论文-主文.md")),
    ("工程版", os.path.join(PROJ, "平台", "论文-工程.md")),
    ("交接", os.path.join(PROJ, "交接.md")),
]

N = 8


def norm(t):
    t = re.sub(r"`[^`]*`", " CODE ", t)
    t = re.sub(r"[^\w\u4e00-\u9fff]+", " ", t)
    return re.sub(r"\s+", " ", t).strip().lower()


def grams(t, n=N):
    w = norm(t).split()
    return [" ".join(w[i:i + n]) for i in range(max(0, len(w) - n + 1))]


def main():
    paper = io.open(PAPER, encoding="utf-8").read()
    pg = grams(paper)
    pset = set(pg)
    print("合并稿 %d 个 %d-gram" % (len(pg), N))
    print()
    print("%-14s %10s %10s %8s" % ("来源", "其 gram 数", "重合 gram", "重合率"))
    print("-" * 48)
    for name, path in SOURCES:
        if not os.path.exists(path):
            print("%-14s  缺失" % name)
            continue
        src = io.open(path, encoding="utf-8").read()
        sg = set(grams(src))
        common = pset & sg
        print("%-14s %10d %10d %7.2f%%" % (name, len(sg), len(common),
                                           100.0 * len(common) / max(1, len(pset))))

    # 找最长重合片段（针对项目主文）
    print()
    print("=== 与项目主文的最长连续重合片段（前 5 段）===")
    src = io.open(SOURCES[0][1], encoding="utf-8").read()
    sw = norm(src).split()
    pw = norm(paper).split()
    sset = {}
    for i in range(max(0, len(sw) - N + 1)):
        sset.setdefault(" ".join(sw[i:i + N]), []).append(i)

    found, i = [], 0
    while i < len(pw) - N:
        key = " ".join(pw[i:i + N])
        if key in sset:
            # 向后延伸
            j = i + N
            while j < len(pw) and " ".join(pw[j - N + 1:j + 1]) in sset:
                j += 1
            found.append((j - i, i, " ".join(pw[i:j])))
            i = j
        else:
            i += 1
    found.sort(reverse=True)
    for L, pos, txt in found[:5]:
        if L < N + 4:
            break
        print("  [%d 词重合] %s" % (L, txt[:220]))
    print()
    print("最长重合片段长度：%d 词" % (found[0][0] if found else 0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
