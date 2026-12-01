#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""81_coordinates_612 —— 按 S14 口径（612 有效注入）重算四坐标。

与 80_coordinates 的区别（对抗评审明确要求的两点）：
  1) **先排除 36 条无效注入，再重采样**。顺序反了，bootstrap CI 就是错的——
     因为无效注入属于「不构成缺陷」，不属于逃逸分母。
  2) 分母从 648 改成 612；主值域（基线 PASS）从 263 改成 250。

坐标映射：
  α = E_cov（可寻址域）· β = E_disc（规约可判定性）· γ = E_det（检出）· ε = detected（未逃逸）
  δ 拦截不按比率报（它是容量，见 80 的结论），这里只给「E_abs 占比」作对照。

输出：04-证据/主结果/coordinates_612.json
"""
from __future__ import annotations

import io
import json
import os
import random
from collections import Counter, defaultdict
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of

ARCH = _root()
PN = os.path.join(_dir_of('evidence'), "recalc_with_null.json")
P3 = os.path.join(ARCH, "04-证据", "基准副本", "p3_30papers.json")
TAU = 0.9
B = 2000
SEED = 20261130

COORD = [("alpha", "E_cov", "可寻址域"),
         ("beta", "E_disc", "规约可判定性"),
         ("gamma", "E_det", "检出"),
         ("delta_ratio", "E_abs", "拦截(占比，仅对照)"),
         ("epsilon", "detected", "未逃逸")]


def rates(rows):
    n = len(rows)
    c = Counter(r["stage"] for r in rows)
    d = {k: (c.get(s, 0) / n if n else 0.0) for k, s, _ in COORD}
    d["n"] = n
    d["counts"] = {s: c.get(s, 0) for _k, s, _ in COORD}
    return d


def pct(xs, q):
    xs = sorted(xs)
    return xs[max(0, min(len(xs) - 1, int(q * len(xs))))]


def main() -> int:
    pn = json.load(io.open(PN, encoding="utf-8"))
    p3 = json.load(io.open(P3, encoding="utf-8"))
    info = p3["paper_info"]
    recs = pn["per_record"]

    # ① 先排除无效注入
    valid = [r for r in recs if not r["s14_null"]]
    dropped = len(recs) - len(valid)
    by = defaultdict(list)
    for r in valid:
        by[r["paper"]].append(r)

    pass_p = [p for p in by if info[p]["base_ratio"] >= TAU]
    all_p = list(by)

    print("=" * 96)
    print("S14 口径：原始 %d 条 → 剔除 %d 条无效 → 有效 %d 条" % (len(recs), dropped, len(valid)))
    print("版数：全部 %d 篇 / 基线 PASS %d 篇" % (len(all_p), len(pass_p)))
    print("=" * 96)
    print("%-16s %-5s %-5s %s" % ("域", "篇", "条",
                                  "".join("%-24s" % nm for _k, _s, nm in COORD)))
    out = {"tau": TAU, "B": B, "seed": SEED, "n_raw": len(recs),
           "n_dropped": dropped, "n_valid": len(valid), "domains": {}}

    for label, keys in (("全体·有效", all_p), ("基线PASS·有效", pass_p)):
        rows = [r for k in keys for r in by[k]]
        st = rates(rows)
        rng = random.Random(SEED)
        bs = defaultdict(list)
        for _ in range(B):
            pick = [rng.choice(keys) for _ in keys]
            sub = [r for k in pick for r in by[k]]
            s = rates(sub)
            for k, _x, _y in COORD:
                bs[k].append(s[k])
        ci = {k: [round(pct(bs[k], 0.025), 4), round(pct(bs[k], 0.975), 4)]
              for k, _x, _y in COORD}
        line = "%-16s %-5d %-5d" % (label, len(keys), st["n"])
        line += "".join("%-24s" % ("%.3f[%.3f,%.3f]" % (st[k], ci[k][0], ci[k][1]))
                        for k, _x, _y in COORD)
        print(line)
        out["domains"][label] = dict(n_papers=len(keys), n_records=st["n"],
                                     rates={k: round(st[k], 6) for k, _x, _y in COORD},
                                     counts=st["counts"], ci95=ci)

    # ② 按缺陷类型（主域 PASS·有效）
    print()
    print("=" * 96)
    print("按缺陷类型分解（域 = 基线PASS·有效，%d 条）" % out["domains"]["基线PASS·有效"]["n_records"])
    print("=" * 96)
    rows = [r for k in pass_p for r in by[k]]
    print("%-12s %-5s %s" % ("类型", "条", "".join("%-22s" % nm for _k, _s, nm in COORD)))
    byk = {}
    for kind in ("arith", "population", "fabricated", "unit", "temporal"):
        sub = [r for r in rows if r["kind"] == kind]
        if not sub:
            continue
        st = rates(sub)
        byk[kind] = {"n": st["n"], "counts": st["counts"],
                     "rates": {k: round(st[k], 6) for k, _x, _y in COORD}}
        print("%-12s %-5d %s" % (kind, st["n"],
                                 "".join("%-22s" % "%.3f(%d)" % (st[k], st["counts"][s])
                                         for k, s, _ in COORD)))
    out["by_kind_pass_valid"] = byk

    # ③ 恒等式自检（整数计数）
    print()
    print("=" * 96)
    print("恒等式自检（α+β+γ+δ+ε 计数和应等于条数）")
    print("=" * 96)
    for label in out["domains"]:
        d = out["domains"][label]
        tot = sum(d["counts"].values())
        ok = tot == d["n_records"]
        print("  %-16s %d / %d  %s" % (label, tot, d["n_records"], "OK" if ok else "**FAIL**"))
        out["domains"][label]["identity_ok"] = ok

    # ④ 与 648 旧口径的对照
    print()
    print("=" * 96)
    print("与 648 旧口径对照")
    print("=" * 96)
    old_all = {"alpha": 0.194, "beta": 0.082, "gamma": 0.153, "delta_ratio": 0.222, "epsilon": 0.349}
    new_all = out["domains"]["全体·有效"]["rates"]
    for k, _s, nm in COORD:
        print("  %-12s 648: %.3f → 612: %.3f   差 %+.3f" % (nm, old_all[k], new_all[k], new_all[k] - old_all[k]))

    o = os.path.join(_dir_of('evidence'), "coordinates_612.json")
    json.dump(out, io.open(o, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print()
    print("已写", o)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
