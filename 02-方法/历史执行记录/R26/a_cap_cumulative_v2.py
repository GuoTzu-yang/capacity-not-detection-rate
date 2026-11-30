#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""累积注入 v2：只选基线 PASS 的篇 + 位置去重 + k 扫到 120

v1 的错（第 38 次）：选篇时没控制 base_unt < A_cap，
  3/4 篇本来就是 FAIL 样本，k*=1 是平凡的。

v2 规矩：
  1. 只选 base_ratio ≥ 0.9 的篇（这样 E_abs 才有意义）
  2. 注入位置去重（同一 token 多次出现只用最靠前的一处）
  3. k 扫到 120，覆盖 A_cap 大的篇
  4. 报告「注入有效率」= 新增 unt / k，因为闭式需要乘它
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
KS = [1, 3, 5, 8, 12, 16, 20, 30, 45, 60, 90, 120]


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


# 收集基线 PASS 的篇
passing = []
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
    if not best or bestn < 40:
        continue
    tex = io.open(best, encoding="utf-8", errors="replace").read()
    base = V.trace(tex, [{"t": pool}])
    br = base.get("traced_ratio", 0)
    if br >= TAU:
        passing.append((p, pool, tex, base, br, bestn))

print("基线 PASS 的篇：%d 篇" % len(passing))
for p, _pool, _t, _b, br, n in passing:
    print("  %-14s N=%-4d ratio=%.4f  A_cap=%d"
          % (p, n, br, int((1 - TAU) * n)))
print()

# 选 A_cap 最小和最大的各两篇（跨度大）
passing.sort(key=lambda z: z[5])
picks = passing[:2] + passing[-2:] if len(passing) >= 4 else passing
print("选 %d 篇（A_cap 跨度 %d–%d）"
      % (len(picks), int((1 - TAU) * picks[0][5]),
         int((1 - TAU) * picks[-1][5])))
print()

print("=" * 110)
print("累积注入：unt(k) 与 A_cap")
print("=" * 110)
print("  篇            N   base_unt  A_cap  k*预测  " +
      " ".join("k=%-3d" % k for k in KS))
print("  " + "-" * 104)

summary = []
for p, pool, tex, base, br, N in picks:
    bu = len(base.get("untraced") or [])
    acap = int((1 - TAU) * N)
    kstar = max(1, acap + 1 - bu)

    # 去重位置
    seen = set()
    spots = []
    for tok, _l in V.extract_numbers(tex):
        if len(tok) > 8:
            continue
        try:
            a = float(tok)
        except ValueError:
            continue
        for m in re.finditer(r"(?<![\w.])" + re.escape(tok) + r"(?![\w])",
                             tex):
            s = m.start()
            if s in seen:
                continue
            seen.add(s)
            ntok = "%g" % (a * 1.37)
            if ntok == tok:
                break
            spots.append((s, s + len(tok), ntok))
            break
    spots.sort()

    row = []
    for k in KS:
        if k > len(spots):
            row.append("—")
            continue
        newtex = tex
        for s, e, nt in reversed(spots[:k]):
            newtex = newtex[:s] + nt + newtex[e:]
        tr = V.trace(newtex, [{"t": pool}])
        un = len(tr.get("untraced") or [])
        r = tr.get("traced_ratio", 1.0)
        row.append("%d%s%s" % (un, "*" if un > acap else "",
                               "" if r >= TAU else "!"))
    print("  %-13s %4d  %7d  %5d  %6d   %s"
          % (p, N, bu, acap, kstar, " ".join("%-5s" % x for x in row)))
    summary.append(dict(paper=p, N=N, base_unt=bu, acap=acap, kstar=kstar,
                        n_spots=len(spots),
                        curve=[dict(k=k, unt=(None if x == "—" else
                                              int(x.rstrip("*!"))),
                                    over="*" in x, fail="!" in x)
                               for k, x in zip(KS, row)]))

print()
print("  * = unt 已超 A_cap；! = traced_ratio < τ（整篇 FAIL）")
print()

print("=" * 110)
print("闭式检验与注入有效率")
print("=" * 110)
for s in summary:
    first_over = next((pt["k"] for pt in s["curve"] if pt["over"]), None)
    pts = [(pt["k"], pt["unt"]) for pt in s["curve"] if pt["unt"] is not None]
    eff = None
    if len(pts) >= 2:
        k0, u0 = pts[0]
        k1, u1 = pts[-1]
        eff = (u1 - s["base_unt"]) / k1 if k1 else None
    print("  %-13s A_cap=%-4d k*预测=%-4d 首次超容量 k=%-5s 注入有效率=%s"
          % (s["paper"], s["acap"], s["kstar"],
             first_over if first_over else "未超",
             ("%.2f" % eff) if eff is not None else "—"))

print()
print("  ⇒ 若有效率 << 1，闭式应修正为 k* ≈ (A_cap + 1 − base_unt) / 有效率")
print("  ⇒ 若有效率 ≈ 1，闭式原样成立")

json.dump(dict(tau=TAU, summary=summary),
          io.open(os.path.join(M, "out", "a_cap_cumulative_v2.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/a_cap_cumulative_v2.json")
