#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核实 V.trace 的 untraced 到底是什么格式

E_det=14 而 ut=1 ⇒ 「标了=否」的判据错了。
必须先看清 untraced 里存的是什么字符串。
"""
import io
import json
import os
import re
import sys

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
sys.path.insert(0, M)
import verify as V                                    # noqa: E402

EXT = os.path.join(M, "out", "external_corpus_extracted")
NUM = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")


def tabular_numbers(tex):
    nums = []
    for m in re.finditer(
            r"\\begin\{(tabular|array|tabularx|longtable)\*?\}"
            r"(?:\{[^{}]*\})?(.*?)\\end\{\1\*?\}", tex, re.S):
        for mm in NUM.finditer(m.group(2)):
            try:
                nums.append(float(mm.group(0)))
            except ValueError:
                pass
    return nums


root = os.path.join(EXT, "2004.14974")
files = []
for r, _d, fs in os.walk(root):
    for f in sorted(fs):
        if f.endswith(".tex"):
            files.append(os.path.join(r, f))
tex_all = "\n".join(io.open(x, encoding="utf-8", errors="replace").read()
                    for x in files)
pool = tabular_numbers(tex_all)

main = os.path.join(root, "tables", "results-dev-bootstrap.tex")
tex = io.open(main, encoding="utf-8", errors="replace").read()
print("主文件 %d 字符，池 %d" % (len(tex), len(pool)))

# 基线
tr = V.trace(tex, [{"t": pool}])
print()
print("=" * 74)
print("基线 trace 的返回")
print("=" * 74)
for k, v in tr.items():
    if k == "untraced":
        print("  untraced : %d 条，前 3：%r" % (len(v), v[:3]))
    else:
        print("  %-12s %r" % (k, v))

# 做一次注入：0.8 → 1.096
s = tex.find("0.8")
print()
print("=" * 74)
print("注入 0.8 → 1.096")
print("=" * 74)
print("  '0.8' 位置：%s" % s)
if s < 0:
    # 找任何 0.8 形态
    m = re.search(r"(?<![\w.])0\.8(?![\w])", tex)
    print("  正则找 0.8：%s" % (m.start() if m else None))
    s = m.start() if m else -1

if s >= 0:
    end = s + 3
    ntex = tex[:s] + "1.096" + tex[end:]
    cand2 = V.extract_numbers(ntex)
    toks2 = [t for t, _l in cand2]
    tr2 = V.trace(ntex, [{"t": pool}])
    print("  注入后 N=%d" % len(cand2))
    print("  注入后 trace：")
    for k, v in tr2.items():
        if k == "untraced":
            print("    untraced : %d 条" % len(v))
            for u in v[:5]:
                print("      %r" % (u,))
        else:
            print("    %-10s %r" % (k, v))
    print()
    print("  '1.096' 在 toks2 里？%s" % ("1.096" in toks2))
    hit = [t for t in toks2 if t.startswith("1.09")]
    print("  toks2 里 1.09* 的项：%s" % hit)
    print()
    print("  " + "=" * 70)
    print("  ⇒ 若 untraced 里的 tok 就是 '1.096'，那它**被标了**，")
    print("     而 ratio=0.993 ≥ 0.9 ⇒ 整篇 PASS ⇒ 应归 **E_abs**，不是 E_det。")
    print("  " + "=" * 70)
