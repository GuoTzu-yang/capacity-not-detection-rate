#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""累积注入臂 k ∈ {1, 5, 10, 15, 20, 30, 40}：验证 k* = A_cap + 1 − base_unt

R24 的错（第 37 次）：
  注入是「单条」的（每次从原始 tex 只改一处），所以 untraced 增量恒为 1，
  而 A_cap = ⌊(1−τ)N⌋ 是 3–106 ⇒ 永远不超 ⇒ 「基线 PASS 时逃逸 100%」是算术必然。

本脚本改累积：一次改 k 处，看 unt(k) 何时越过 A_cap。
预言（千问闭式）：翻转点 k* = A_cap + 1 − base_unt。
"""
import bisect
import io
import json
import os
import re
import sys

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
sys.path.insert(0, M)
import verify as V                                    # noqa: E402

EXT = os.path.join(M, "out", "external_corpus_extracted")
TAU = 0.9
EPS = 1e-12
NUM = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")
KS = [1, 5, 10, 15, 20, 30, 40, 60]


def collect_tex(root):
    out = []
    for r, _d, fs in os.walk(root):
        for f in sorted(fs):
            if f.endswith(".tex"):
                out.append(os.path.join(r, f))
    return out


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


def unt_num(tr):
    out = 0
    for u in (tr.get("untraced") or []):
        out += 1
    return out


# 选 4 篇：A_cap 差异大（N 小/中/大）
cands = []
for p in sorted(os.listdir(EXT)):
    root = os.path.join(EXT, p)
    if not os.path.isdir(root):
        continue
    files = collect_tex(root)
    if not files:
        continue
    tex_all = "\n".join(io.open(x, encoding="utf-8", errors="replace").read()
                        for x in files)
    pool = tabular_numbers(tex_all)
    if len(pool) < 100:
        continue
    best, bestn = None, 0
    for x in files:
        tx = io.open(x, encoding="utf-8", errors="replace").read()
        nn = len(V.extract_numbers(tx))
        if nn > bestn:
            best, bestn = x, nn
    if best and bestn >= 40:
        cands.append((p, pool, best, bestn))

# 取 N 跨度大的四篇
cands.sort(key=lambda z: z[3])
picks = [cands[0], cands[len(cands) // 3], cands[2 * len(cands) // 3],
         cands[-1]]
print("选 4 篇（N 从 %d 到 %d）" % (picks[0][3], picks[-1][3]))
print()

print("=" * 100)
print("累积注入：unt(k) vs A_cap")
print("=" * 100)
print("  篇            N   base_unt  A_cap  k*预测   " +
      "  ".join("k=%-3d" % k for k in KS))
print("  " + "-" * 94)

summary = []
for p, pool, main, bestn in picks:
    tex = io.open(main, encoding="utf-8", errors="replace").read()
    cand = V.extract_numbers(tex)
    base = V.trace(tex, [{"t": pool}])
    bu = unt_num(base)
    N = base.get("n_numbers", 0)
    acap = int((1 - TAU) * N)
    kstar = max(1, acap + 1 - bu)

    # 候选注入位：所有 token（去重位置）
    spots = []
    for tok, _l in cand:
        if len(tok) > 8:
            continue
        try:
            a = float(tok)
        except ValueError:
            continue
        s = tex.find(tok)
        if s < 0:
            continue
        # 用 ×1.37 制造「不在池里」的值
        ntok = "%g" % (a * 1.37)
        if ntok == tok:
            continue
        spots.append((s, s + len(tok), tok, ntok))
    spots.sort()

    # 单调地累积替换（从后往前，避免位置漂移）
    row = []
    for k in KS:
        if k > len(spots):
            row.append("—")
            continue
        chosen = spots[:k]
        newtex = tex
        for s, e, _o, _n in reversed(chosen):
            newtex = newtex[:s] + _n + newtex[e:]
        tr = V.trace(newtex, [{"t": pool}])
        un = unt_num(tr)
        r = tr.get("traced_ratio", 1.0)
        mark = "*" if un > acap else " "
        row.append("%-5d%s" % (un, mark))
    print("  %-13s %4d  %7d  %5d  %6d   %s"
          % (p, N, bu, acap, kstar, "  ".join(row)))
    summary.append(dict(paper=p, N=N, base_unt=bu, acap=acap, kstar=kstar,
                        curve=[dict(k=k, unt=(int(x.strip().rstrip("*"))
                                              if x.strip() not in ("—", "")
                                              else None))
                               for k, x in zip(KS, row)]))

print()
print("  * = unt 已超过 A_cap（该篇应判 FAIL）")
print()

print("=" * 100)
print("闭式检验")
print("=" * 100)
for s in summary:
    # 找第一个超 A_cap 的 k
    first_over = None
    for pt in s["curve"]:
        if pt["unt"] is not None and pt["unt"] > s["acap"]:
            first_over = pt["k"]
            break
    print("  %-13s A_cap=%-4d k*预测=%-4d 实测首次超容量 k=%s  %s"
          % (s["paper"], s["acap"], s["kstar"],
             first_over if first_over is not None else "未超（k≤%d）" % KS[-1],
             "✔ 符合" if first_over == s["kstar"] else
             ("≈ 接近" if first_over and abs(first_over - s["kstar"]) <= 5
              else "✘ 偏离")))

json.dump(dict(tau=TAU, picks=[p[0] for p in picks], summary=summary),
          io.open(os.path.join(M, "out", "a_cap_cumulative.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/a_cap_cumulative.json")
