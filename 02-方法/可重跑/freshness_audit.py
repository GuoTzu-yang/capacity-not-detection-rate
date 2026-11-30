#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""freshness_audit.py — 改过源、忘了重建产物？这里会红。

为什么要有这一道（本轮实测的教训）：

    我改了摘要（72 of 72 -> 50 of 50），跑了 final_check，九个脚本全绿。
    但 paper.tex 和 paper.pdf 里仍然是「72 of 72」—— 因为 final_check 的九个
    脚本里没有 md2tex 和 tex_compile，它检查 PDF 却不重建 PDF。

    于是「全绿」的含义变成了「旧的 PDF 是干净的」，而源文件里的改动从未进过 PDF。
    这正是论文 §10.2 说的那类错误：检查通过了，但它看的是旧东西。

判据（三条链，每条都不能倒序）：

    05-文档/论文/*.md  ->  合并稿-全文.md        （merge_paper.py）
    合并稿-全文.md      ->  paper.tex             （md2tex.py）
    paper.tex          ->  paper.pdf              （tex_compile.py）

    任何一环的产物比源旧，就说明需要重建。

用法：
    python freshness_audit.py            检查；不新鲜则 exit 1
    python freshness_audit.py --rebuild  检查后按需重建，再复检
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from _paths import root as _root, dir_of as _dir_of  # noqa: E402

ARCH = _root()
PAPER_SRC = _dir_of("paper_src") or os.path.join(ARCH, "05-文档", "论文")
PAPER_OUT = _dir_of("paper") or os.path.join(ARCH, "05-文档", "投稿包")


def mtime(p):
    return os.path.getmtime(p) if os.path.exists(p) else None


def fmt(t):
    return time.strftime("%H:%M:%S", time.localtime(t)) if t else "(无)"


def main():
    merged = os.path.join(PAPER_SRC, "合并稿-全文.md")
    tex = os.path.join(PAPER_OUT, "paper.tex")
    pdf = os.path.join(PAPER_OUT, "paper.pdf")

    missing = [p for p in (merged, tex, pdf) if not os.path.exists(p)]
    if missing:
        print("**缺文件**: %s" % ", ".join(os.path.basename(m) for m in missing))
        return 1

    # 源：9 个分节 md 里最新的那个
    sections = [os.path.join(PAPER_SRC, f) for f in os.listdir(PAPER_SRC)
                if f.endswith(".md") and not f.startswith("_") and f != "合并稿-全文.md"]
    src_newest = max((mtime(p) for p in sections if mtime(p)), default=0)
    src_name = max((p for p in sections if mtime(p)), key=mtime, default="?")
    src_name = os.path.basename(src_name)

    m_md, m_tex, m_pdf = mtime(merged), mtime(tex), mtime(pdf)

    print("=" * 74)
    print("链条与时间戳")
    print("=" * 74)
    print("  %-34s %s  (%s)" % ("05-文档/论文/*.md（最新一个）", fmt(src_newest), src_name))
    print("  %-34s %s" % ("合并稿-全文.md", fmt(m_md)))
    print("  %-34s %s" % ("paper.tex", fmt(m_tex)))
    print("  %-34s %s" % ("paper.pdf", fmt(m_pdf)))
    print()

    bad = []
    # 容差 2 秒：同一批命令内的先后差异不算陈旧
    TOL = 2.0
    if m_md + TOL < src_newest:
        bad.append("合并稿旧于分节 md（%s 比合并稿新）— 需要 merge_paper.py" % src_name)
    if m_tex + TOL < m_md:
        bad.append("paper.tex 旧于合并稿 — 需要 md2tex.py")
    if m_pdf + TOL < m_tex:
        bad.append("paper.pdf 旧于 paper.tex — 需要 tex_compile.py")

    if bad:
        print("**链条断裂 %d 处**" % len(bad))
        for b in bad:
            print("  - " + b)
        return 1

    print("全部新鲜：md -> 合并稿 -> tex -> pdf 顺序正确。")
    return 0


def rebuild():
    """无条件按顺序重建：merge -> md2tex -> tex_compile。"""
    py = sys.executable
    for script, args in (
        ("merge_paper.py", []),
        ("md2tex.py", [os.path.join(PAPER_SRC, "合并稿-全文.md"),
                       os.path.join(PAPER_OUT, "paper.tex")]),
        ("tex_compile.py", []),
    ):
        p = os.path.join(HERE, script)
        print("  -> %s" % script)
        subprocess.run([py, p] + args, cwd=HERE)


if __name__ == "__main__":
    # --force：不看当前状态，先重建再复检。final_check 用这个 ——
    #   因为它的第 6 个脚本 merge_paper 每次都会改合并稿，若先检查后重建，
    #   走出这一步时就又脏了。
    if "--force" in sys.argv:
        print("[1/2] 无条件重建")
        rebuild()
        print()
        print("[2/2] 复检")
        sys.exit(main())

    if "--rebuild" in sys.argv:
        print("[1/2] 检查")
        rc = main()
        if rc != 0:
            print()
            print("[2/2] 重建")
            rebuild()
            print()
            print("[复检]")
            rc = main()
        sys.exit(rc)
    sys.exit(main())
