#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pdf_lint.py — 查 PDF 里的「符号层」缺陷。

为什么要有这一道（本会话第 42 次检测器错）：

    我用哨兵串 "\\x02TILDE\\x02" 给不换行空格占位，结果 \\x02 被剥掉，
    PDF 上印出 "Fig.TILDE7"。而当时：
        tex_compile      错误 0
        Overfull         0
        claim_audit      191 条全过
        section_audit    全过
        grep "Fig.~"     0 处   <- 我当时唯一的验证，它过了

    「A 消失了」和「A 被 B 替换了」在「A 不在」这个判据下是同一个结果。
    所以我查了 1 项，漏了 4 项。

这个脚本查的就是那 4 项 + 另外几类符号层缺陷：
    1. 哨兵/占位串泄漏（\\x00-\\x02、TILDE、HELD、__HOLD）
    2. LaTeX 命令泄漏（textbackslash / textasciitilde / textasciicircum）
    3. 空命令参数（\\cmd{}）
    4. 圆括号、方括号配对
    5. 字面波浪号（Fig.~ / Table.~，应该是空格）
    6. 中文残留（英文论文里只允许有意的例子）
"""
import os
import re
import subprocess
import sys

ARCH = None  # 由 _paths 决定，不用 dirname 硬算
PDF = None


def _init_paths():
    """走 _paths，不硬算层级。

    PATHS：第一版写 os.path.dirname 三次，在开发树（02-方法/可重跑 -> 根）对，
    到发布树（scripts/ -> 根）多退一级，找不到 paper.pdf，干净 clone 里退出码 1。
    同一个错我在 section_audit 上刚犯过一次。
    """
    global ARCH, PDF
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _paths import root as _root, dir_of as _dir_of
    ARCH = _root()
    paper_dir = _dir_of("paper") or os.path.join(ARCH, "05-文档", "投稿包")
    PDF = os.path.join(paper_dir, "paper.pdf")


_init_paths()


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
    return re.sub(r"\s+", " ", r.stdout or "")


def main():
    t = pdf_text(PDF)
    fails = []

    # ① 哨兵泄漏
    print("[1] 哨兵/占位串泄漏")
    sentinels = ["\x00", "\x01", "\x02", "\x03", "TILDE", "HELD", "__HOLD", "\ufffd"]
    leaked = [(s, t.count(s)) for s in sentinels if t.count(s)]
    if leaked:
        for s, n in leaked:
            print("    **泄漏**: %r × %d" % (s, n))
            fails.append("sentinel leaked: %r" % s)
    else:
        print("    无")

    # ② LaTeX 命令泄漏
    print("[2] LaTeX 命令泄漏")
    cmds = ["textbackslash", "textasciitilde", "textasciicircum", "begin{", "end{"]
    leaked = [(s, t.count(s)) for s in cmds if t.count(s)]
    if leaked:
        for s, n in leaked:
            print("    **泄漏**: %s × %d" % (s, n))
            fails.append("latex leaked: %s" % s)
    else:
        print("    无")

    # ③ 空命令参数
    print("[3] 空命令参数")
    empty = re.findall(r"\\[a-zA-Z]+\{\}", t)
    if empty:
        print("    **%d 处**: %s" % (len(empty), empty[:5]))
        fails.append("empty command args: %d" % len(empty))
    else:
        print("    无")

    # ④ 括号配对
    print("[4] 括号配对")
    for op, cl, name in (("(", ")", "圆括号"), ("[", "]", "方括号"), ("{", "}", "花括号")):
        a, b = t.count(op), t.count(cl)
        ok = a == b
        print("    %-6s %4d / %4d  %s" % (name, a, b, "OK" if ok else "**不配对**"))
        if not ok:
            fails.append("%s unbalanced: %d/%d" % (name, a, b))

    # ⑤ 字面波浪号
    print("[5] 字面波浪号（应为空格）")
    tilde = len(re.findall(r"(?:Fig|Table|Eq|Section|§)\.~", t))
    if tilde:
        print("    **%d 处**" % tilde)
        fails.append("literal tilde: %d" % tilde)
    else:
        print("    无")

    # ⑥ 中文残留
    print("[6] 中文残留")
    cn = re.findall(r"[\u4e00-\u9fff]{2,}", t)
    if cn:
        print("    %d 段: %s" % (len(cn), [c[:20] for c in cn[:5]]))
        print("    （若为有意的例子则不算缺陷；本脚本只报不判）")
    else:
        print("    无")

    print()
    if fails:
        print("**不通过 %d 项**" % len(fails))
        for f in fails:
            print("  - " + f)
        return 1
    print("全部通过：PDF 的符号层干净")
    return 0


if __name__ == "__main__":
    sys.exit(main())
