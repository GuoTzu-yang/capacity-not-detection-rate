#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""71_delta_hat_p1 —— 实验 1 方案 A：把 p 压到 1，测纯算术。

上一版（70）失败原因：注入点用 `NUM.finditer(原文)` 定位，而判定对象是
`extract_numbers` 处理后的 token 集。落在 preamble / bibliography / \\ref{} /
标识符编号里的注入对 N 与 untraced 毫无影响 ⇒ 生效比例 p≈0.6 ⇒ 12 篇 δ̂ 恒 +2。

本版的修法：**用 trace 反馈筛注入点**。一个位置只有同时满足
    ① 替换后 n_numbers 不变
    ② 替换后 n_untraced 恰好 +1
才被接受为注入位。于是「注入 k 条 ⇒ untraced = base_unt + k」严格成立（p = 1），
此时 δ̂ 测的是**闭式的算术正确性**，而不是注入器的有效性。

预期：δ̂ ≡ 0。若成立，则「A_cap 闭式」是**恒等式而非经验发现**——与已撤回的 R4 同一性质，
这本身是论文必须写明的一条边界。
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import time
from collections import Counter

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
PER_PAPER_BUDGET = 180.0           # 单篇探点+二分的总秒数上限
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


def inject_pairs(tex, pairs):
    out = tex
    for s, e, t in sorted(pairs, key=lambda z: -z[0]):
        out = out[:s] + t + out[e:]
    return out


def main() -> int:
    info = BASE["paper_info"]
    ids = sorted(info)
    rows = []
    t_start = time.time()
    print("%-14s %-7s %-6s %-6s %-7s %-8s %-7s %-6s %s"
          % ("paper", "N", "bu", "Acap", "pred", "measured", "delta", "spots", "状态"))
    for p in ids:
        root = os.path.join(CORPUS, p)
        if not os.path.isdir(root):
            continue
        files = [os.path.join(r, f) for r, _d, fs in os.walk(root)
                 for f in sorted(fs) if f.endswith(".tex")]
        allt = "\n".join(open(x, encoding="utf-8", errors="replace").read() for x in files)
        pool = tabular_numbers(allt)
        best, bestn = None, 0
        for x in files:
            nn = len(V.extract_numbers(open(x, encoding="utf-8", errors="replace").read()))
            if nn > bestn:
                best, bestn = x, nn
        if best is None:
            continue
        tex = open(best, encoding="utf-8", errors="replace").read()
        tp = time.time()
        base = V.trace(tex, [{"t": pool}])
        N, bu = base["n_numbers"], base["n_untraced"]
        # 两种代数等价、浮点不等价的 A_cap
        acap_a = math.floor((1 - TAU) * N)      # 原口径（qwen_answers 用的）
        acap_b = math.floor(N - TAU * N)        # 浮点安全：先算 τN 再从 N 减
        pred_a = acap_a + 1 - bu
        pred_b = acap_b + 1 - bu
        pred = max(pred_a, pred_b)
        if pred < 1:
            rows.append(dict(paper=p, N=N, base_unt=bu, acap_a=acap_a, acap_b=acap_b,
                             pred_a=pred_a, pred_b=pred_b, status="baseline_fail"))
            print("%-14s %-7d %-6d %-6d/%-6d %-5d/%-5d %-8s %-7s %-6s %s"
                  % (p, N, bu, acap_a, acap_b, pred_a, pred_b, "-", "-", "-",
                     "baseline-fail"), flush=True)
            continue
        need = pred + 2
        # 池外填充数
        ps = set(pool)
        filler = []
        x = 9000000
        while len(filler) < need + 5:
            if float(x) not in ps:
                filler.append(str(x))
            x += 1
        # 只在 \begin{document} 之后取候选
        m0 = re.search(r"\\begin\{document\}", tex)
        off = m0.end() if m0 else 0
        cands = [(mm.start(), mm.end()) for mm in NUM.finditer(tex, off)]
        good = []
        for s, e in cands:
            if len(good) >= need or time.time() - tp > PER_PAPER_BUDGET:
                break
            ntex = tex[:s] + filler[0] + tex[e:]
            tr = V.trace(ntex, [{"t": pool}])
            if tr["n_numbers"] == N and tr["n_untraced"] == bu + 1:
                good.append((s, e))
        if len(good) < pred:
            rows.append(dict(paper=p, N=N, base_unt=bu, acap=acap, pred=pred,
                             status="no_good_spots", n_good=len(good)))
            print("%-14s %-7d %-6d %-6d %-7d %-8s %-7s %-6d %s"
                  % (p, N, bu, acap, pred, "-", "-", "-", len(good), "no-good-spots"),
                  flush=True)
            continue

        def ratio_after(k):
            pairs = [(s, e, filler[i + 1]) for i, (s, e) in enumerate(good[:k])]
            return V.trace(inject_pairs(tex, pairs), [{"t": pool}])

        lo, hi = 1, pred + 2
        while lo < hi and time.time() - tp < PER_PAPER_BUDGET:
            mid = (lo + hi) // 2
            r = ratio_after(mid)["traced_ratio"]
            if r < TAU:
                hi = mid
            else:
                lo = mid + 1
        measured = lo
        delta = measured - pred
        rows.append(dict(paper=p, N=N, base_unt=bu, acap_a=acap_a, acap_b=acap_b,
                         pred_a=pred_a, pred_b=pred_b,
                         measured=measured, delta_a=measured - pred_a,
                         delta_b=measured - pred_b, status="ok",
                         n_good=len(good), seconds=round(time.time() - tp, 1)))
        print("%-14s %-7d %-6d %-6d/%-6d %-5d/%-5d %-8d %+d/%+d %-6d ok  (%.1fs)"
              % (p, N, bu, acap_a, acap_b, pred_a, pred_b, measured,
                 measured - pred_a, measured - pred_b, len(good),
                 time.time() - tp), flush=True)

    ok = [r for r in rows if r["status"] == "ok"]
    print()
    print("=" * 78)
    print("汇总（p = 1，纯算术）")
    print("=" * 78)
    print("  状态分布：%s" % dict(Counter(r["status"] for r in rows)))
    print("  可判定 %d / %d 篇" % (len(ok), len(rows)))
    if ok:
        for key, label in (("delta_a", "⌊(1−τ)N⌋ 原口径"), ("delta_b", "⌊N−τN⌋ 浮点安全")):
            ds = [r[key] for r in ok]
            zero = sum(1 for d in ds if d == 0)
            print("  %-22s δ̂: min=%+d max=%+d 中位=%+d  零值 %d/%d (%.0f%%)"
                  % (label, min(ds), max(ds), sorted(ds)[len(ds)//2],
                     zero, len(ds), 100.0*zero/len(ds)))
        zb = sum(1 for r in ok if r["delta_b"] == 0)
        print("  ⇒ 闭式在 p=1 下：原口径 %d/%d 成立；浮点安全口径 %d/%d 成立"
              % (sum(1 for r in ok if r["delta_a"] == 0), len(ok), zb, len(ok)))
        print("  逐篇 delta_a/delta_b：%s"
              % ", ".join("%s:%+d/%+d" % (r["paper"][-8:], r["delta_a"], r["delta_b"])
                          for r in ok))
    out = os.path.join(_dir_of('evidence'), "delta_hat_p1.json")
    json.dump({"tau": TAU, "p": 1.0, "rows": rows,
               "total_seconds": round(time.time() - t_start, 1)},
              open(out, "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=1)
    print("  已写", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
