#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""md_polish.py — 把 Markdown 合并稿预处理成 polish_check.py 能正确读的纯正文，
                然后调用那个已验证过的检查器。

为什么不直接改 polish_check.py：
    那个脚本有 8 条自校（7 类缺陷各造一个 + 干净样本 0 误报），**动它会作废自校**。
    所以这里只在它前面加一层：把表格、标题、代码块、引用块、分隔线剥掉，
    只留英文正文段落，写成临时 .tex 再交给它。

    实测过它直接在 Markdown 上跑会报：句数 159 / 平均句长 93.6 / 最长 935 词
    ——那是因为表格行和标题被当成了句子。**这类误报会让真命中被淹掉。**
"""
import io
import os
import re
import subprocess
import sys
import tempfile

PAPER = sys.argv[1]
CHECKER = sys.argv[2]


def extract_body(t):
    out, code, skip_next = [], False, False
    for ln in t.split("\n"):
        s = ln.strip()
        if s.startswith("```"):
            code = not code
            continue
        if code:
            continue
        if not s or s == "---":
            continue
        if s.startswith("#") or s.startswith("|") or s.startswith(">"):
            continue
        # 跳过中文行（检查器是中英混排规则，中文会干扰句切）
        if re.search(r"[\u4e00-\u9fff]", s) and not re.search(r"[a-z]{4,}", s):
            continue
        # 去掉行内代码与加粗标记，保留文字
        s = re.sub(r"`[^`]*`", " CODE ", s)
        s = s.replace("**", "").replace("*", "")
        out.append(s)
    return "\n\n".join(out)


t = io.open(PAPER, encoding="utf-8").read()
body = extract_body(t)

tmp = os.path.join(tempfile.gettempdir(), "_md_body.tex")
io.open(tmp, "w", encoding="utf-8", newline="\n").write(body)

wc = len(body.split())
print("预处理：原 %d 词 → 纯正文 %d 词（剥掉标题/表格/代码/引用）" % (len(t.split()), wc))
print()

cp = subprocess.run([sys.executable, CHECKER, tmp], capture_output=True, text=True,
                    encoding="utf-8")
print(cp.stdout or "")
if cp.stderr:
    print("[stderr] " + cp.stderr[-500:])
print("[临时文件] " + tmp)
sys.exit(cp.returncode)
