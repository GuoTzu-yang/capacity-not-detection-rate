#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""91_oracle_score —— 实验 2（二）：人工盲核填完后算 precision。

读：04-证据/oracle/盲核表.csv（末两列由人填）+ 抽样清单.json（形态、来源、真实分布）
报：未加权 / 按真实形态分布加权 / 内部与外部分开 / U 的敏感性

为什么必须加权
--------------
抽样时 `3dp+` 层被刻意过采样（真实占比低但最可能被判错）。直接算 Y/(Y+N) 会
把这一层的错误率放大到不真实的比例。加权用**真实形态占比**还原。

判据（K2）：precision < 0.95 ⇒ 停止一切基于该 oracle 的结论，先修解析器。
"""
from __future__ import annotations

import csv
import json
import os
import sys
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of

ARCH = _root()
OUT = os.path.join(ARCH, "04-证据", "oracle")
FORMS = ("int", "1dp", "2dp", "3dp+")


def load_filled():
    p = os.path.join(OUT, "盲核表.csv")
    if not os.path.exists(p):
        sys.exit("找不到盲核表.csv，先跑 90_oracle_sample.py")
    rows = []
    with open(p, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            v = (r.get("判定(Y/N/U)") or "").strip().upper()[:1]
            rows.append(dict(id=r["编号"], src=r["来源"], form=r["形态"],
                             tok=r["token"], verdict=v,
                             reason=(r.get("理由(可空)") or "").strip()))
    return rows


def prec(rows):
    y = sum(1 for r in rows if r["verdict"] == "Y")
    n = sum(1 for r in rows if r["verdict"] == "N")
    u = sum(1 for r in rows if r["verdict"] == "U")
    blank = sum(1 for r in rows if r["verdict"] not in ("Y", "N", "U"))
    return dict(Y=y, N=n, U=u, blank=blank,
                precision=(y / (y + n)) if (y + n) else None,
                precision_UasN=(y / (y + n + u)) if (y + n + u) else None)


def main() -> int:
    mf = json.load(open(os.path.join(OUT, "抽样清单.json"), encoding="utf-8"))
    rows = load_filled()
    filled = [r for r in rows if r["verdict"] in ("Y", "N", "U")]
    if not filled:
        print("盲核表还没有任何判定（%d 行全空）。" % len(rows))
        print("填法：`判定` 列填 Y / N / U；U 请在 `理由` 列写一句。")
        return 2
    print("已填 %d / %d 行" % (len(filled), len(rows)))
    if len(filled) < len(rows):
        print("  ⚠ 未填完，以下结果只覆盖已填部分")
    print()

    result = {"n_total": len(rows), "n_filled": len(filled), "groups": {}}

    def show(label, subset):
        st = prec(subset)
        print("  %-14s n=%-3d  Y=%-3d N=%-3d U=%-3d  precision=%.4f   (U全算N: %.4f)"
              % (label, len(subset), st["Y"], st["N"], st["U"],
                 st["precision"] if st["precision"] is not None else -1,
                 st["precision_UasN"] if st["precision_UasN"] is not None else -1))
        result["groups"][label] = st
        return st

    print("=" * 88)
    print("1 未加权")
    print("=" * 88)
    show("全部", filled)
    show("内部", [r for r in filled if r["src"].startswith("内部")])
    show("外部", [r for r in filled if not r["src"].startswith("内部")])

    print()
    print("=" * 88)
    print("2 按形态分层")
    print("=" * 88)
    print("  %-6s %-5s %-4s %-4s %-4s %s" % ("形态", "n", "Y", "N", "U", "precision"))
    per_form = {}
    for f in FORMS:
        sub = [r for r in filled if r["form"] == f]
        if not sub:
            continue
        st = prec(sub)
        per_form[f] = st
        print("  %-6s %-5d %-4d %-4d %-4d %s"
              % (f, len(sub), st["Y"], st["N"], st["U"],
                 "%.4f" % st["precision"] if st["precision"] is not None else "-"))

    print()
    print("=" * 88)
    print("3 按真实形态分布加权（消除 3dp+ 过采样）")
    print("=" * 88)
    pop = mf["population_form_counts"]
    for scope, key in (("内部", "internal"), ("外部", "external")):
        p = pop.get(key, {})
        tot = sum(p.values())
        if not tot:
            continue
        sub_all = [r for r in filled if (r["src"].startswith("内部") == (scope == "内部"))]
        num, wsum = 0.0, 0.0
        detail = []
        for f in FORMS:
            if f not in per_form or per_form[f]["precision"] is None:
                continue
            w = p.get(f, 0) / tot
            num += w * per_form[f]["precision"]
            wsum += w
            detail.append("%s: w=%.4f p=%.4f" % (f, w, per_form[f]["precision"]))
        if wsum > 0:
            wp = num / wsum
            print("  %s  加权 precision = %.4f   （覆盖真实占比 %.1f%%）"
                  % (scope, wp, 100 * wsum))
            print("     %s" % " | ".join(detail))
            result["groups"][scope + "_weighted"] = dict(
                weighted_precision=round(wp, 6), coverage=round(wsum, 4))

    print()
    print("=" * 88)
    print("4 判据（K2）")
    print("=" * 88)
    allst = result["groups"].get("全部", {})
    p_all = allst.get("precision")
    if p_all is None:
        print("  没填 Y 或 N，无法判定")
    elif p_all < 0.95:
        print("  precision = %.4f < 0.95  ⇒ **K2 触发**：停止一切基于该 oracle 的结论，先修解析器"
              % p_all)
        result["k2_triggered"] = True
    else:
        print("  precision = %.4f ≥ 0.95  ⇒ K2 不触发" % p_all)
        result["k2_triggered"] = False

    print()
    print("=" * 88)
    print("5 分歧清单（判为 N 或 U 的，供修规则）")
    print("=" * 88)
    bad = [r for r in filled if r["verdict"] in ("N", "U")]
    if not bad:
        print("  无")
    for r in bad[:40]:
        print("  [%s] %-12s %-5s %r  %s" % (r["verdict"], r["src"][:12], r["form"],
                                            r["tok"], r["reason"][:60]))
    result["disagreements"] = [dict(id=r["id"], src=r["src"], form=r["form"],
                                    tok=r["tok"], verdict=r["verdict"],
                                    reason=r["reason"]) for r in bad]

    out = os.path.join(OUT, "oracle_score.json")
    json.dump(result, open(out, "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=1)
    print()
    print("已写", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
