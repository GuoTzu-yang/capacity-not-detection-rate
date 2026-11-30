#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""62_base_recheck —— 主数据 base 部分的 30 篇全量对账。

为什么不用 41：
  41 要跑 750 次注入（30 篇 × 25 条），而 2611.34758/results-numbers.tex 有 2.72 MB
  （其余平均 13 KB），单篇数十万 token × 25 次 ⇒ 数十分钟且会主导整体耗时。
  但 41 的 paper_info 只依赖**每篇一次** base trace。所以对账 base 只需 30 次 trace。

对账对象：`04-证据/基准副本/p3_30papers.json` 的 paper_info
  每篇四个字段：n（S1 分母）/ base_untraced / base_ratio / pool

判据：30 篇 × 4 字段全部相同 ⇒ 主数据的分母与基线部分在当前树上可重算。
      （648 条注入的那部分另由 40 号脚本的逐键对账 + 判据等价 12/12 覆盖）
"""
from __future__ import annotations

import json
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


def main() -> int:
    info = BASE["paper_info"]
    ids = sorted(info)
    print("基准 paper_info: %d 篇，n_records=%d，tau=%s"
          % (len(ids), BASE["n_records"], BASE["tau"]))
    print()
    print("%-14s %-7s %-7s %-7s %-9s %-9s %s"
          % ("paper", "n", "n_ref", "pool", "base", "base_ref", "一致"))
    t0 = time.time()
    ok = 0
    bad = []
    rows = []
    for p in ids:
        root = os.path.join(CORPUS, p)
        if not os.path.isdir(root):
            print("%-14s  **目录缺失**" % p)
            bad.append(p)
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
            print("%-14s  **无 tex**" % p)
            bad.append(p)
            continue
        t1 = time.time()
        tex = open(best, encoding="utf-8", errors="replace").read()
        tr = V.trace(tex, [{"t": pool}])
        dt = time.time() - t1
        n = tr["n_numbers"]
        bu = tr["n_untraced"]
        br = round(tr["traced_ratio"], 6)
        ref = info[p]
        same = (n == ref["n"] and bu == ref["base_untraced"]
                and br == ref["base_ratio"] and len(pool) == ref["pool"])
        if same:
            ok += 1
        else:
            bad.append(p)
        flag = "OK" if same else "DIFF"
        print("%-14s %-7d %-7d %-7d %-9.6f %-9.6f %s  (%.1fs)"
              % (p, n, ref["n"], len(pool), br, ref["base_ratio"], flag, dt),
              flush=True)
        rows.append(dict(paper=p, n=n, n_ref=ref["n"], pool=len(pool),
                         pool_ref=ref["pool"], base=br,
                         base_ref=ref["base_ratio"], untraced=bu,
                         untraced_ref=ref["base_untraced"], same=same,
                         trace_seconds=round(dt, 2)))

    print()
    print("=" * 78)
    print("一致 %d / %d 篇" % (ok, len(ids)))
    print("总耗时 %.1f s" % (time.time() - t0))
    if bad:
        print("不一致：", bad)
    out = os.path.join(_dir_of('evidence'), "base_recheck.json")
    json.dump({"n_papers": len(ids), "n_same": ok, "mismatch": bad,
               "rows": rows, "total_seconds": round(time.time() - t0, 1)},
              open(out, "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=1)
    print("已写", out)
    return 0 if not bad else 2


if __name__ == "__main__":
    sys.exit(main())
