#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P3 第一块：用外部 arXiv 论文的 tabular 环境当「输出池」

为什么需要这一步：
  `V.trace(tex, outputs)` 需要 outputs（JSON 对象）。
  arXiv 论文没有配套的 data.json，但**有 tabular 表**——那就是论文自己的源数据。
  于是可以在真实外部文档上跑门，不需要 paper.py，也不需要 MedSci。

判据（本轮先只验证「可行」）：
  1. 能抽出 tabular 里的数字（≥20 个，否则该篇不够用）
  2. 包成 [{"t": [num,...]}] 喂给 V.collect_output_numbers，非空
  3. 能算出该篇的 EDC
"""
import io
import json
import os
import re
import sys
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
sys.path.insert(0, M)
import verify as V                                    # noqa: E402

EXT = os.path.join(M, "out", "external_corpus_extracted")
NUM = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")


def collect_tex(root):
    out = []
    for r, _d, fs in os.walk(root):
        for f in sorted(fs):
            if f.endswith(".tex"):
                out.append(os.path.join(r, f))
    return out


def tabular_numbers(tex):
    """抽所有 tabular/array 环境里的数字"""
    nums = []
    for m in re.finditer(
            r"\\begin\{(tabular|array|tabularx|longtable)\*?\}"
            r"(?:\{[^{}]*\})?(.*?)\\end\{\1\*?\}",
            tex, re.S):
        body = m.group(2)
        for mm in NUM.finditer(body):
            tok = mm.group(0)
            try:
                nums.append(float(tok))
            except ValueError:
                pass
    return nums


def prose_numbers(tex):
    """用 verify 的提取器抽正文数字（这是 N 的来源）"""
    return V.extract_numbers(tex)


papers = sorted(os.listdir(EXT)) if os.path.isdir(EXT) else []
print("已解压论文：%d 篇" % len(papers))
print()

print("=" * 88)
print("逐篇：tabular 数字数 / 正文 token 数 / EDC")
print("=" * 88)
print("  论文             .tex数  tabular数  N(正文)   EDC(scale) EDC(strict)")
print("  " + "-" * 78)
rows = []
for aid in papers:
    root = os.path.join(EXT, aid)
    if not os.path.isdir(root):
        continue
    files = collect_tex(root)
    if not files:
        continue
    tex = "\n".join(io.open(p, encoding="utf-8", errors="replace").read()
                    for p in files)
    tab = tabular_numbers(tex)
    cand = prose_numbers(tex)
    tokens = []
    for tok, _l in cand:
        try:
            tokens.append((float(tok), V._written_decimals(tok)))
        except ValueError:
            continue
    if len(tab) < 20 or not tokens:
        rows.append(dict(paper=aid, n_tex=len(files), n_tab=len(tab),
                         n_tokens=len(tokens), skip=True))
        continue
    outputs = [{"t": tab}]
    pool = V.collect_output_numbers(outputs)

    import bisect
    arr = sorted(pool)
    EPS = 1e-12

    def make_has(allow):
        def has(x):
            for sc in ((1.0, 100.0, 0.01) if allow else (1.0,)):
                tgt = x / sc
                i = bisect.bisect_left(arr, tgt)
                for j in (i - 1, i, i + 1):
                    if 0 <= j < len(arr) and abs(arr[j] - tgt) <= EPS:
                        return True
            return False
        return has

    def edc(allow):
        h = make_has(allow)
        disc = 0
        for a, d in tokens:
            if not h(a):
                continue
            step = 1.0 if d == 0 else 10 ** (-d)
            if not h(a + step) and not h(a - step):
                disc += 1
        return disc / len(tokens) if tokens else 0.0

    e1, e2 = edc(True), edc(False)
    rows.append(dict(paper=aid, n_tex=len(files), n_tab=len(tab),
                     n_tokens=len(tokens), pool=len(pool),
                     edc_scale=round(e1, 4), edc_strict=round(e2, 4),
                     skip=False))
    print("  %-14s %5d  %9d  %7d    %8.1f%%  %9.1f%%"
          % (aid, len(files), len(tab), len(tokens), 100 * e1, 100 * e2))

ok = [r for r in rows if not r.get("skip")]
sk = [r for r in rows if r.get("skip")]
print()
print("=" * 88)
print("汇总")
print("=" * 88)
print("  可用：%d 篇；跳过（tabular<20 或无 token）：%d 篇" % (len(ok), len(sk)))
if ok:
    es = sorted(r["edc_scale"] for r in ok)
    et = sorted(r["edc_strict"] for r in ok)
    print("  EDC(scale)  中位 %.1f%%  范围 [%.1f%%, %.1f%%]"
          % (100 * es[len(es) // 2], 100 * es[0], 100 * es[-1]))
    print("  EDC(strict) 中位 %.1f%%  范围 [%.1f%%, %.1f%%]"
          % (100 * et[len(et) // 2], 100 * et[0], 100 * et[-1]))
    up = sum(1 for r in ok if r["edc_strict"] > r["edc_scale"])
    print("  strict > scale：%d/%d" % (up, len(ok)))
    print()
    print("  ⇒ 若 strict>scale 在外部论文上也占多数，则 R21 的跨尺度效应**外部成立**。")
    print("  ⇒ 若 EDC 跨篇变异仍大（>2 倍），则 R22 的「池结构决定」也外部成立。")
if sk:
    print()
    print("  跳过的：%s" % [(r["paper"], r["n_tab"], r["n_tokens"]) for r in sk][:12])

json.dump(dict(rows=rows, n_ok=len(ok), n_skip=len(sk)),
          io.open(os.path.join(M, "out", "p3_tabular_pool.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/p3_tabular_pool.json")
