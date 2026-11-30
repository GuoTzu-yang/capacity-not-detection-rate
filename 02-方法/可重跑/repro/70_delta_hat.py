#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""70_delta_hat —— 实验 1：A_cap 闭式的可失败预言检验。

被检验的闭式（SPEC v1.2 §4 + qwen_answers.pilot 反解）：
    A_cap  = ⌊(1−τ)·N⌋            ← 注意 (1−0.9) 在浮点里是 0.0999…，N=40 得 3 而非 4
    k*     = ⌈(A_cap + 1 − base_unt) / p⌉
    FAIL   ⟺  traced_ratio < τ

可失败预言：若闭式正确，则「注入 k* 条则 FAIL、注入 k*−1 条仍 PASS」处处成立，
即 δ̂ = measured − ceil 应为 0。

为什么这只用一个 τ：别的 τ 只改 A_cap，不改结构。

工程要点（省掉 41 那个 30 分钟的坑）：
  · 注入用**池外数**（9000000+i），保证每条都真的变成 untraced ⇒ p = 1
    （pilot 里 p=0.93/0.89 是注入有失效，把「闭式对不对」和「注入好不好」混在一起了）
  · 找拐点用**二分**，log2(A_cap) ≈ 5 次 trace，而不是 A_cap 次累积
  · 单篇 trace 超时则跳过并标注，不拖死整轮
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import time

ARCH = _root()
sys.path.insert(0, os.path.join(ARCH, "02-方法", "核"))
import numeric_trace as V          # noqa: E402
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of

CORPUS = _dir_of('corpus')
BASE = json.load(open(os.path.join(ARCH, "04-证据", "基准副本", "p3_30papers.json"),
                      encoding="utf-8"))
TAU = 0.9
PER_TRACE_BUDGET = 90.0            # 单次 trace 超过这个秒数就跳过该篇

NUM = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")


def tabular_numbers(tex):
    out = []
    for m in re.finditer(r"\\begin\{(tabular|array|tabularx|longtable)\*?\}"
                         r"(?:\{[^{}]*\})?(.*?)\\end\{\1\*?\}", tex, re.S):
        for mm in NUM.finditer(m.group(2)):
            try:
                out.append(float(mm.group(0)))
            except ValueError:
                pass
    return out


def pick_pool(pool):
    """注入候选：与池无交的整数序列。"""
    ps = set(pool)
    cand = []
    x = 9000000
    while len(cand) < 400:
        if float(x) not in ps:
            cand.append(str(x))
        x += 1
    return cand


TOKRE_TMPL = r"(?<![\w.])%s(?![\w])"


def inject(tex, pairs):
    """pairs: [(start, end, newtok)]，从后往前替换以免位移。"""
    out = tex
    for s, e, t in sorted(pairs, key=lambda z: -z[0]):
        out = out[:s] + t + out[e:]
    return out


def main() -> int:
    info = BASE["paper_info"]
    ids = sorted(info)
    rows = []
    t_start = time.time()
    print("%-14s %-6s %-6s %-6s %-7s %-8s %-8s %-7s %s"
          % ("paper", "N", "bu", "Acap", "pred", "measured", "delta", "p", "状态"))
    for p in ids:
        root = os.path.join(CORPUS, p)
        if not os.path.isdir(root):
            continue
        files = [os.path.join(r, f) for r, _d, fs in os.walk(root)
                 for f in sorted(fs) if f.endswith(".tex")]
        allt = "\n".join(open(x, encoding="utf-8", errors="replace").read()
                         for x in files)
        pool = tabular_numbers(allt)
        best, bestn = None, 0
        for x in files:
            nn = len(V.extract_numbers(
                open(x, encoding="utf-8", errors="replace").read()))
            if nn > bestn:
                best, bestn = x, nn
        if best is None:
            continue
        tex = open(best, encoding="utf-8", errors="replace").read()

        t0 = time.time()
        base = V.trace(tex, [{"t": pool}])
        dt = time.time() - t0
        N = base["n_numbers"]
        bu = base["n_untraced"]
        acap = math.floor((1 - TAU) * N)
        pred = math.ceil((acap + 1 - bu) / 1.0)      # p = 1（池外数必生效）

        if dt > PER_TRACE_BUDGET:
            print("%-14s %-6d %-6d %-6d %-7d %-8s %-8s %-7s skip(trace %.0fs)"
                  % (p, N, bu, acap, pred, "-", "-", "-", dt), flush=True)
            rows.append(dict(paper=p, N=N, base_unt=bu, acap=acap, pred=pred,
                             measured=None, delta=None, status="skip_too_slow",
                             trace_base_ratio=round(base["traced_ratio"], 6),
                             trace_seconds=round(dt, 2)))
            continue

        # 基线已 FAIL 的篇不在检验范围内：闭式只预言「何时从 PASS 掉到 FAIL」
        if pred < 1:
            print("%-14s %-6d %-6d %-6d %-7d %-8s %-8s %-7s baseline-fail"
                  % (p, N, bu, acap, pred, "-", "-", "-"), flush=True)
            rows.append(dict(paper=p, N=N, base_unt=bu, acap=acap, pred=pred,
                             measured=None, delta=None, status="baseline_fail",
                             trace_base_ratio=round(base["traced_ratio"], 6),
                             trace_seconds=round(dt, 2)))
            continue

        # 可注入位置：**只取已被溯源的 token**（注入它才会让 untraced 真 +1）
        # 上一版错在筛「值不在池精确集合里」——那些本来就是 untraced，注入无效，
        # 导致 7 篇基线 PASS 的篇 δ̂ 全部恰为 2（系统性偏差）。
        unt_tok = set(str(u.get("token")) for u in (base.get("untraced") or []))
        spots = []
        for m in NUM.finditer(tex):
            tok = m.group(0)
            if tok in unt_tok:
                continue
            spots.append((m.start(), m.end(), tok))
            if len(spots) >= pred + 2:
                break
        if len(spots) < pred:
            print("%-14s %-6d %-6d %-6d %-7d %-8s %-8s %-7s no-enough-spots(%d)"
                  % (p, N, bu, acap, pred, "-", "-", "-", len(spots)), flush=True)
            rows.append(dict(paper=p, N=N, base_unt=bu, acap=acap, pred=pred,
                             measured=None, delta=None, status="no_spots",
                             n_spots=len(spots),
                             trace_base_ratio=round(base["traced_ratio"], 6),
                             trace_seconds=round(dt, 2)))
            continue

        filler = pick_pool(pool)

        def ratio_after(k):
            pairs = [(s, e, filler[i]) for i, (s, e, _t) in enumerate(spots[:k])]
            return V.trace(inject(tex, pairs), [{"t": pool}])["traced_ratio"]

        lo, hi = 1, pred + 2
        slow = False
        while lo < hi:
            mid = (lo + hi) // 2
            t1 = time.time()
            r = ratio_after(mid)
            if time.time() - t1 > PER_TRACE_BUDGET:
                slow = True
                break
            if r < TAU:
                hi = mid
            else:
                lo = mid + 1
        if slow:
            print("%-14s %-6d %-6d %-6d %-7d %-8s %-8s %-7s skip(bisect slow)"
                  % (p, N, bu, acap, pred, "-", "-", "-"), flush=True)
            rows.append(dict(paper=p, N=N, base_unt=bu, acap=acap, pred=pred,
                             measured=None, delta=None, status="skip_bisect_slow",
                             trace_seconds=round(dt, 2)))
            continue
        measured = lo
        delta = measured - pred
        rows.append(dict(paper=p, N=N, base_unt=bu, acap=acap, pred=pred,
                         measured=measured, delta=delta, status="ok",
                         trace_seconds=round(dt, 2)))
        print("%-14s %-6d %-6d %-6d %-7d %-8d %-8d %-7s ok"
              % (p, N, bu, acap, pred, measured, delta, 1.0), flush=True)

    ok_rows = [r for r in rows if r["status"] == "ok"]
    print()
    print("=" * 78)
    print("汇总")
    print("=" * 78)
    from collections import Counter
    print("  状态分布：%s" % dict(Counter(r["status"] for r in rows)))
    print("  可判定篇数 %d / %d（只含基线 PASS 的篇）" % (len(ok_rows), len(rows)))
    if ok_rows:
        ds = [r["delta"] for r in ok_rows]
        zero = sum(1 for d in ds if d == 0)
        print("  δ̂ = measured − pred：min=%d max=%d 中位=%s 均值=%.2f"
              % (min(ds), max(ds), sorted(ds)[len(ds) // 2], sum(ds) / len(ds)))
        print("  δ̂ == 0 的篇数：%d / %d（%.0f%%）"
              % (zero, len(ds), 100.0 * zero / len(ds)))
        print("  ⇒ 可失败预言「δ̂ 处处为 0」%s"
              % ("成立" if zero == len(ds) else "**不成立**"))
        print("  逐篇 δ̂：%s"
              % ", ".join("%s:%+d" % (r["paper"][-8:], r["delta"]) for r in ok_rows))
    skipped = [r for r in rows if r["status"] != "ok"]
    if skipped:
        print("  跳过 %d 篇：%s" % (len(skipped),
                                  ", ".join(r["paper"] + "(" + r["status"] + ")"
                                            for r in skipped[:6])))
    out = os.path.join(_dir_of('evidence'), "delta_hat.json")
    json.dump({"tau": TAU, "p_assumed": 1.0, "rows": rows,
               "total_seconds": round(time.time() - t_start, 1)},
              open(out, "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=1)
    print("  已写", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
