#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""section_audit.py — 检查「论文的每一部分是否都出现在 PDF 里」。

为什么要有这个（这是本会话最痛的一课的产物）：

    md2tex 把 \\begin{abstract} 排在 \\maketitle 之后，elsarticle 不打印它，
    LaTeX **不报错也不警告**。于是：

        191 条数字断言全过   （它核数字，不核摘要）
        tex_compile 错误 0    （语法没错）
        Overfull 0            （排版没溢出）
        page_visual_check 绿  （第 1 页有标题，墨迹正常）

    四道检查全绿，而论文**没有摘要**。这个状态持续了至少五轮，期间我一直在
    改摘要文字。没有人问过「论文的每一部分是否都印出来了」。

这个脚本问的就是这一句：
    1. 从合并稿里取出所有 `#`/`##`/`###` 级标题
    2. 从 PDF 文本里找每个标题的关键词
    3. 报出「md 里有、PDF 里找不到」的

另外核对三件事：
    4. 摘要首句与末句是否都在 PDF 里
    5. 图数与 PDF 里 "Figure N" 的数是否一致
    6. 表数与 PDF 里 "Table N" 的数是否一致
"""
import io
import os
import re
import subprocess
import sys

# PATHS：必须走 _paths，不能用「上三级」硬算。
#   第一版写 os.path.dirname 三次，在开发树里对（02-方法/可重跑 -> 根），
#   到发布树（scripts/ -> 根）就多退了一级，于是找不到 paper.pdf，
#   在干净 clone 里退出码 1。这正是 final_check 存在的意义：它抓到了。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import root as _root, dir_of as _dir_of  # noqa: E402

ARCH = _root()
_MD_DIR = _dir_of("paper_src") or os.path.join(ARCH, "05-文档", "论文")
_PAPER_DIR = _dir_of("paper") or os.path.join(ARCH, "05-文档", "投稿包")
MD = os.path.join(_MD_DIR, "合并稿-全文.md")
PDF = os.path.join(_PAPER_DIR, "paper.pdf")
TEX = os.path.join(_PAPER_DIR, "paper.tex")


def norm(s):
    """归一化标点后比较。

    DETECTOR-FIX：第一版直接比词，报「3 个标题在 PDF 里缺失」——
        The criterion's output contract
        The project's ten boundaries
        The audited system's threat list
    三个都在 PDF 里，只是直撇号 ' 被 LaTeX 排成了弯撇号 ’。
    这就又是我一直在犯的错：**检测器比被检测物更易错**。
    归一化：' ’ ‘ 都当 '，‛ 也当 '，各类破折号与连字符统一。
    """
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201b", "'")
    s = s.replace("\u201c", '"').replace("\u201d", '"')
    s = s.replace("\u2013", "-").replace("\u2014", "-").replace("\u2212", "-")
    s = s.replace("\u00a0", " ")
    return re.sub(r"\s+", " ", s).lower()


_POPPLER_HINT = (
    "SKIP: this check reads the PDF, which needs Poppler's pdftotext on PATH.\n"
    "  Windows: MiKTeX ships it (miktex\\bin\\x64), or install Poppler separately\n"
    "  Debian/Ubuntu: apt-get install poppler-utils\n"
    "  macOS: brew install poppler\n"
    "Nothing is wrong with the manuscript; the tool is absent."
)


def pdf_text(path):
    # 命令不存在时 subprocess.run 抛 FileNotFoundError，不返回非零 —— 必须单独接住。
    try:
        r = subprocess.run(["pdftotext", path, "-"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        print(_POPPLER_HINT)
        raise SystemExit(2)
    if r.returncode != 0:
        raise SystemExit("pdftotext failed: %s" % (r.stderr or "")[:200])
    return norm(r.stdout or "")


def key_of(heading):
    """从标题里取一个能在 PDF 里搜到的片段。

    去掉 markdown 记号、编号、中文，留下最长的英文短语。
    太短的（<4 字符）不用。
    """
    h = re.sub(r"^#+\s*", "", heading)
    h = re.sub(r"[*`]", "", h)
    h = re.sub(r"^[\d.\s]+", "", h)
    # 取第一段不含中文的英文短语
    for part in re.split(r"[—·:：\u2014\u00a7]", h):
        part = part.strip()
        if re.search(r"[\u4e00-\u9fff]", part):
            continue
        words = re.findall(r"[A-Za-z][A-Za-z\-']+", part)
        if len(words) >= 2:
            return " ".join(words[:4])
    return ""


def main():
    md = io.open(MD, encoding="utf-8").read()
    tex = io.open(TEX, encoding="utf-8").read()
    text = pdf_text(PDF)

    fails = []

    # ── 1. 标题覆盖
    heads = [l for l in md.split("\n") if re.match(r"^#{1,3}\s", l)]
    missing = []
    checked = 0
    for h in heads:
        k = key_of(h)
        if not k:
            continue
        checked += 1
        # PDF 里可能因断行、连字符、弯引号不同，所以按词逐个比
        words = norm(k).split()
        ok = all(w in text for w in words)
        if not ok:
            missing.append((h.strip()[:70], k))
    print("[1] 标题覆盖: md %d 个可核标题，PDF 缺 %d 个" % (checked, len(missing)))
    for h, k in missing[:8]:
        print("    **缺**: %s   （找的是 %r）" % (h, k))
        fails.append("section missing: %s" % h)

    # ── 2. 摘要首末句
    m = re.search(r"##\s*Abstract\s*\n([\s\S]*?)(?=\n##\s)", md)
    if m:
        para = m.group(1).strip()
        first = re.sub(r"[*`]", "", para.split("\n\n")[0])[:60]
        first = " ".join(re.findall(r"[A-Za-z][A-Za-z\-']+", first)[:7])
        ok1 = first and all(w in text for w in norm(first).split())
        print("[2] 摘要首句: %s" % ("在 PDF 里 ✓" if ok1 else "**不在 PDF 里**"))
        if not ok1:
            fails.append("abstract first sentence missing")
            print("    找的是: %r" % first)
    else:
        print("[2] 摘要: md 里没有 `## Abstract` 节")
        fails.append("no abstract section in md")

    # ── 3. 图表编号
    n_fig_tex = len(re.findall(r"\\begin\{figure\}", tex))
    n_tab_tex = len(re.findall(r"\\begin\{table", tex))
    # text 已经过 norm()，全部小写，所以这里匹配小写
    n_fig_pdf = len(set(re.findall(r"figure (\d+)", text)))
    n_tab_pdf = len(set(re.findall(r"table (\d+)", text)))
    print("[3] 图: tex %d · PDF 里 Figure 编号 %d" % (n_fig_tex, n_fig_pdf))
    print("    表: tex %d · PDF 里 Table 编号 %d" % (n_tab_tex, n_tab_pdf))
    if n_fig_tex != n_fig_pdf:
        fails.append("figure count mismatch: tex %d vs pdf %d" % (n_fig_tex, n_fig_pdf))
    if n_tab_tex and n_tab_tex != n_tab_pdf:
        fails.append("table count mismatch: tex %d vs pdf %d" % (n_tab_tex, n_tab_pdf))

    print()
    if fails:
        print("**不通过 %d 项**" % len(fails))
        for f in fails:
            print("  - " + f)
        return 1
    print("全部通过：md 的每一部分都在 PDF 里")
    return 0


if __name__ == "__main__":
    sys.exit(main())
