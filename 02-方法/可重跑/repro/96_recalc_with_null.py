#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""96_recalc_with_null —— 按 SPEC S14 重算逃逸率（剔除 E_null）。

背景（实验 4）
--------------
648 条注入里 20.6% 的注入值落在池元素上（`min|v−p|/|v| < 1e-9`）。
它们在数学上不可能制造未溯源——池里有它，门判 traced。
但现行 `judge()` 把它们归进 `E_det`（门检出但没拦住），而门根本没看见它们。

所以这里做两件事：
  1. 判每条注入是否有效（S14）
  2. **两个口径并列**：全体 648 / 有效（剔除 E_null）

不做的事：不重跑 trace（`stages` 与 `records` 都在基准里，只需重新归类）。
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

ARCH = _root()
sys.path.insert(0, os.path.join(ARCH, "02-方法", "核"))
import numeric_trace as V          # noqa: E402
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of

CORPUS = _dir_of('corpus')
BASE = json.load(open(os.path.join(ARCH, "04-证据", "基准副本", "p3_30papers.json"),
                      encoding="utf-8"))
TAU = BASE["tau"]
NULL_EPS = 1e-9
NUM = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")
STAGES = ("E_cov", "E_disc", "E_det", "E_abs", "detected")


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
    recs = BASE["records"]
    by_paper = defaultdict(list)
    for r in recs:
        by_paper[r["paper"]].append(r)

    pools = {}
    for p in sorted(info):
        root = os.path.join(CORPUS, p)
        if not os.path.isdir(root):
            continue
        allt = "\n".join(open(os.path.join(r, f), encoding="utf-8", errors="replace").read()
                         for r, _d, fs in os.walk(root)
                         for f in sorted(fs) if f.endswith(".tex"))
        pools[p] = tabular_numbers(allt)

    def defect_value(r):
        tok = r["new"] if r["kind"] != "unit" else r["old"]
        m = NUM.search(str(tok))
        if not m:
            return None
        try:
            return float(m.group(0)), r["kind"]
        except ValueError:
            return None, r["kind"]

    rows = []
    for r in recs:
        got = defect_value(r)
        if got is None or got[0] is None:
            rows.append(dict(r, s14_null=True, pool_dist=None))
            continue
        v, kind = got
        pool = pools.get(r["paper"], [])
        d = min((abs(v - x) for x in pool), default=math.inf)
        rel = d / max(abs(v), 1e-12)
        # unit 类不改数值，它是否「有效」取决于量词改动，不看池距离
        null = (rel < NULL_EPS) and kind != "unit"
        rows.append(dict(r, s14_null=null, pool_dist=round(rel, 12)))

    def report(subset, label):
        n = len(subset)
        c = Counter(x["stage"] for x in subset)
        esc = sum(v for k, v in c.items() if k.startswith("E_"))
        print("  %-22s n=%-4d 逃逸 %-4d = %5.1f%%   %s"
              % (label, n, esc, 100.0 * esc / n if n else 0,
                 " ".join("%s %d" % (s, c.get(s, 0)) for s in STAGES)))
        return dict(label=label, n=n, escape=esc,
                    escape_rate=round(esc / n, 6) if n else None,
                    stages={s: c.get(s, 0) for s in STAGES})

    print("=" * 96)
    print("两个口径（τ = %.1f）" % TAU)
    print("=" * 96)
    out = {}
    out["all"] = report(rows, "全体 648")
    valid = [x for x in rows if not x["s14_null"]]
    out["valid"] = report(valid, "有效（S14 剔除 null）")
    nulls = [x for x in rows if x["s14_null"]]
    out["null"] = report(nulls, "被剔除的 E_null")

    print()
    print("=" * 96)
    print("E_null 的构成")
    print("=" * 96)
    cn = Counter(x["stage"] for x in nulls)
    print("  被剔除 %d 条，它们原本被归为：%s" % (len(nulls), dict(cn)))
    print("  ⇒ 其中最大一块原本记作 **E_det**（%d 条）——"
          "那本该是「门检出但没拦住」，实际是「门根本没看见」" % cn.get("E_det", 0))

    print()
    print("=" * 96)
    print("按缺陷类型看 null 率")
    print("=" * 96)
    print("  %-12s %-6s %-6s %s" % ("类型", "总数", "null", "null率"))
    for kind in ("arith", "population", "fabricated", "unit", "temporal"):
        sub = [x for x in rows if x["kind"] == kind]
        if not sub:
            continue
        nl = sum(1 for x in sub if x["s14_null"])
        print("  %-12s %-6d %-6d %.1f%%" % (kind, len(sub), nl, 100.0 * nl / len(sub)))

    # 主值域（基线 PASS）的两个口径
    pass_p = [k for k in by_paper if info[k]["base_ratio"] >= TAU]
    print()
    print("=" * 96)
    print("主值域（基线 PASS，%d 篇）的两个口径" % len(pass_p))
    print("=" * 96)
    rp_all = [x for x in rows if x["paper"] in pass_p]
    rp_val = [x for x in rp_all if not x["s14_null"]]
    out["pass_all"] = report(rp_all, "PASS · 全体")
    out["pass_valid"] = report(rp_val, "PASS · 有效")

    print()
    print("=" * 96)
    print("对主结果的影响")
    print("=" * 96)
    for k in ("all", "valid"):
        v = out[k]
        print("  %-8s 逃逸率 %.2f%%  (n=%d)" % (k, 100 * v["escape_rate"], v["n"]))
    d = out["valid"]["escape_rate"] - out["all"]["escape_rate"]
    print("  ⇒ 剔除无效注入后，逃逸率变化 %+.2f 个百分点" % (100 * d))
    print("  ⇒ 论文必须报两个口径，或只报有效并给出剔除规则（S14）")

    o = os.path.join(_dir_of('evidence'), "recalc_with_null.json")
    json.dump({"tau": TAU, "null_eps": NULL_EPS, "result": out,
               "null_stage_composition": dict(cn),
               "per_record": [dict(paper=x["paper"], kind=x["kind"], old=x["old"],
                                   new=x["new"], stage=x["stage"],
                                   s14_null=x["s14_null"],
                                   pool_dist=x["pool_dist"]) for x in rows]},
              open(o, "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=1)
    print()
    print("已写", o)
    return 0


if __name__ == "__main__":
    sys.exit(main())
