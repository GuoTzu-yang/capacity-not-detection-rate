#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""80_coordinates —— 实验 3：四坐标表（修正版：δ 是容量不是比率）。

核心修正
--------
初版把四个坐标都当比率报，得到 `基线 PASS 域 ε = 0.000 [0.000, 0.000]`。
那不是发现，是**代数后果**：

    p3_30papers 的 records 是**单条注入**（每条独立替换一处，ratio_after 是替换后的整篇值）。
    单条注入最多让 untraced +1，而 FAIL 需要 untraced > A_cap − base_unt。
    只要 A_cap − base_unt ≥ 1，单条注入就**在数学上不可能**触发 FAIL。

⇒ ε ≡ 0（PASS 域）、δ ≡ 1 是聚合判据的恒等式，与 R4（「注入增量恒为 1.0 ⇒ 算术必然」）
  同一类缺陷的第三次出现。

所以本版把 δ 从比率改成**容量**（条数），并单列一节说明为什么不能当比率。

坐标定义
--------
    α = E_cov  可寻址域       比率
    β = E_disc 规约可判定性   比率
    γ = E_det  检出           比率
    δ = A_cap + 1 − base_unt  拦截容量（**条数**，不可与前三者同尺度比较）
    ε = detected              未逃逸（单条口径下恒为 0）
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
from collections import Counter, defaultdict
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of

ARCH = _root()
BASE = json.load(open(os.path.join(ARCH, "04-证据", "基准副本", "p3_30papers.json"),
                      encoding="utf-8"))
TAU = BASE["tau"]
B = 2000
SEED = 20261130

RATE_COORD = [("alpha", "E_cov", "可寻址域"),
              ("beta", "E_disc", "规约可判定性"),
              ("gamma", "E_det", "检出"),
              ("epsilon", "detected", "未逃逸")]


def rate_stats(records):
    n = len(records)
    c = Counter(r["stage"] for r in records)
    out = {}
    for key, stage, _nm in RATE_COORD:
        out[key] = c.get(stage, 0) / n if n else 0.0
    out["delta_ratio"] = c.get("E_abs", 0) / n if n else 0.0
    out["n"] = n
    out["counts"] = {s: c.get(s, 0) for _k, s, _nm in RATE_COORD}
    out["counts"]["E_abs"] = c.get("E_abs", 0)
    return out


def pct(xs, q):
    xs = sorted(xs)
    return xs[max(0, min(len(xs) - 1, int(q * len(xs))))]


def main() -> int:
    info = BASE["paper_info"]
    recs = BASE["records"]
    by_paper = defaultdict(list)
    for r in recs:
        by_paper[r["paper"]].append(r)
    keys = list(by_paper)

    pass_p = [k for k in keys if info[k]["base_ratio"] >= TAU]
    pass_ne1 = [k for k in pass_p if info[k]["base_ratio"] < 1.0]
    domains = [("domain_all", keys, "全体"),
               ("domain_pass", pass_p, "基线 PASS"),
               ("domain_pass_ne1", pass_ne1, "基线 PASS 且 base_ratio<1")]

    print("=" * 100)
    print("表 1 逃逸三坐标（比率）+ 未逃逸（比率）  —— 主值域 = 基线 PASS")
    print("=" * 100)
    print("%-18s %-5s %-5s %s" % ("域", "篇", "条",
                                  "".join("%-22s" % nm for _k, _s, nm in RATE_COORD)))
    result = {"tau": TAU, "B": B, "seed": SEED, "domains": {}}
    for dname, ks, label in domains:
        rs = [r for k in ks for r in by_paper[k]]
        st = rate_stats(rs)
        rng = random.Random(SEED)
        bs = defaultdict(list)
        for _ in range(B):
            pick = [rng.choice(ks) for _ in ks]
            sub = [r for k in pick for r in by_paper[k]]
            b = rate_stats(sub)
            for k, _s, _nm in RATE_COORD:
                bs[k].append(b[k])
        ci = {k: [round(pct(bs[k], 0.025), 4), round(pct(bs[k], 0.975), 4)]
              for k, _s, _nm in RATE_COORD}
        print("%-18s %-5d %-5d %s" % (dname, len(ks), st["n"],
                                      "".join("%-22s" % "%.3f [%.3f,%.3f]"
                                              % (st[k], ci[k][0], ci[k][1])
                                              for k, _s, _nm in RATE_COORD)))
        result["domains"][dname] = dict(
            label=label, n_papers=len(ks), n_records=st["n"],
            rates={k: round(st[k], 6) for k, _s, _nm in RATE_COORD},
            delta_ratio=round(st["delta_ratio"], 6),
            counts=st["counts"], ci95=ci,
            identity_sum=sum(st[k] for k, _s, _nm in RATE_COORD) + st["delta_ratio"])

    print()
    print("=" * 100)
    print("表 2 δ 拦截：**容量（条）**，不是比率")
    print("=" * 100)
    print("%-14s %-7s %-6s %-7s %-9s %-9s %s"
          % ("paper", "N", "bu", "A_cap", "δ容量", "占N比例", "域"))
    caps = []
    for p in sorted(keys):
        N = info[p]["n"]
        bu = info[p]["base_untraced"]
        acap = math.floor(N - TAU * N)          # 浮点安全口径（见实验 1 报告）
        cap = acap + 1 - bu
        dom = "PASS" if info[p]["base_ratio"] >= TAU else "FAIL"
        caps.append(dict(paper=p, N=N, base_unt=bu, acap=acap, delta_capacity=cap,
                         ratio_of_N=round(cap / N, 6), domain=dom))
        print("%-14s %-7d %-6d %-7d %-9d %-9.4f %s" % (p, N, bu, acap, cap, cap / N, dom))
    pc = [c["delta_capacity"] for c in caps if c["domain"] == "PASS"]
    print()
    print("  基线 PASS 篇（n=%d）δ 容量：min=%d 中位=%d max=%d"
          % (len(pc), min(pc), sorted(pc)[len(pc) // 2], max(pc)))
    print("  δ 作为比率中位 = %.4f —— 但它只是「1 − 1/容纳量」的另一种写法，无独立信息"
          % (1 - 1.0 / (sorted(pc)[len(pc) // 2] + 1)))
    result["delta_capacity"] = caps

    print()
    print("=" * 100)
    print("表 3 ε 的累积口径：ε_cum = 1 / k_need（单条口径下恒为 0，累积口径下才有意义）")
    print("=" * 100)
    p1 = os.path.join(_dir_of('evidence'), "delta_hat_p1.json")
    if os.path.exists(p1):
        d = json.load(open(p1, encoding="utf-8"))
        eps = []
        print("%-14s %-7s %-9s %-11s" % ("paper", "N", "measured", "ε_cum"))
        for r in d["rows"]:
            if r["status"] != "ok":
                continue
            k = r["measured"]
            e = 1.0 / k if k else 0.0
            eps.append(e)
            print("%-14s %-7d %-9d %-11.4f" % (r["paper"], r["N"], k, e))
        if eps:
            eps_sorted = sorted(eps)
            print()
            print("  基线 PASS 篇（n=%d）ε_cum：min=%.4f 中位=%.4f max=%.4f"
                  % (len(eps), eps_sorted[0],
                     eps_sorted[len(eps) // 2], eps_sorted[-1]))
            print("  ⇒ 「拦截」的真实含义：平均每 k_need 条注入才拦住 1 条。")
            print("     单条口径报 ε=0 不是门拦不住，是根本没累积到阈值。")
            result["epsilon_cumulative"] = {
                "definition": "1 / measured_k_need",
                "n": len(eps),
                "min": round(eps_sorted[0], 6),
                "median": round(eps_sorted[len(eps) // 2], 6),
                "max": round(eps_sorted[-1], 6),
                "per_paper": {r["paper"]: round(1.0 / r["measured"], 6)
                              for r in d["rows"] if r["status"] == "ok"},
            }
    else:
        print("  delta_hat_p1.json 缺失，跳过（先跑 71）")

    print()
    print("=" * 100)
    print("表 4 为什么 ε ≡ 0、δ ≡ 1（代数，不是经验）")
    print("=" * 100)
    print("  records 是单条注入：一次只替换一处。")
    print("  ⇒ 单条最多让 untraced +1 ⇒ ratio 最多降 1/N")
    print("  ⇒ FAIL 需 untraced > A_cap − base_unt，即至少需 k_need = A_cap+1−base_unt 条累积")
    print("  只要 k_need ≥ 2，单条注入**在数学上不可能**触发 FAIL ⇒ 必归 E_abs（曾「拦截」）")
    print("  实测：PASS 域 263 条注入里 ε = 0，k_need 最小 = %d" % min(pc))
    print("  ⇒ 与已撤回的 R4（「注入增量恒为 1.0 ⇒ 算术必然」）同类，为第三次出现。")
    result["algebra_note"] = {
        "k_need_min_pass": min(pc),
        "epsilon_zero_is_tautology": True,
        "same_as_retracted_R4": True,
    }

    # 按类型（主域 PASS，比率口径；δ 另计容量）
    print()
    print("=" * 100)
    print("表 4 按缺陷类型（域 = 基线 PASS，%d 篇 %d 条）—— 注意 δ 列仍是单条口径下的产物"
          % (len(pass_p), sum(len(by_paper[k]) for k in pass_p)))
    print("=" * 100)
    rs_pass = [r for k in pass_p for r in by_paper[k]]
    print("%-12s %-5s %s" % ("类型", "条",
                             "".join("%-20s" % nm for _k, _s, nm in RATE_COORD)))
    by_kind = {}
    for kind in ("arith", "population", "fabricated", "unit", "temporal"):
        sub = [r for r in rs_pass if r["kind"] == kind]
        if not sub:
            continue
        st = rate_stats(sub)
        by_kind[kind] = {"n": st["n"],
                         "rates": {k: round(st[k], 6) for k, _s, _nm in RATE_COORD},
                         "counts": st["counts"]}
        print("%-12s %-5d %s" % (kind, st["n"],
                                 "".join("%-20s" % "%.3f (%d)" % (st[k], st["counts"][s])
                                         for k, s, _nm in RATE_COORD)))
    result["by_kind_pass"] = by_kind

    print()
    print("=" * 100)
    print("恒等式自检（α+β+γ+δ+ε 应 = 1，用整数计数判）")
    print("=" * 100)
    for dname, ks, _l in domains:
        c = result["domains"][dname]["counts"]
        tot = sum(c.values())
        n = result["domains"][dname]["n_records"]
        print("  %-18s 计数和 %d / 条数 %d  %s" % (dname, tot, n,
                                                  "OK" if tot == n else "**FAIL**"))
        result["domains"][dname]["identity_by_count"] = (tot == n)

    print()
    print("=" * 100)
    print("S11：主值域判据")
    print("=" * 100)
    print("  基线 PASS 篇数 = %d ⇒ %s" % (len(pass_p),
                                       "可报点估计（≥8）" if len(pass_p) >= 8
                                       else "只报区间（<8）"))

    out = os.path.join(_dir_of('evidence'), "coordinates.json")
    json.dump(result, open(out, "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=1)
    print()
    print("已写", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
