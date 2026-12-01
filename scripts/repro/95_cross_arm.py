#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""95_cross_arm —— 实验 4：跨臂差异分解。

问题
----
审稿人会说：「你测的是注入的缺陷，真实文档里的缺陷不是这样分布的，所以逃逸率不可外推。」
K3 要求：把这句话变成三个可测因子的贡献占比；三项 CI 全跨 0 ⇒ 只能写「两臂不可区分」。

两臂
----
  臂 I（注入）：`p3_30papers.records` 的 648 条，取**注入后的 token** 作为缺陷载体
  臂 R（真实）：同一批文档 **基线** trace 里 untraced 的 token（本来就找不到出处的那些）

三个因子
--------
  F1 形态      numeric_form：int / 1dp / 2dp / 3dp+（离散，4 箱）
  F2 池距离    最近池元素的相对距离 |v−p|/|v|，按量级分箱（连续→离散）
  F3 位置      是否在表格行内（`&` 在同行）—— 表格数字与正文数字的判据敏感度不同

度量：total variation distance（TV），两臂各得一个分布，TV ∈ [0,1]。
      TV=0 表示两臂在该因子上不可区分。
      bootstrap（按篇重抽，B=2000）给 CI。

为什么要按篇重抽：同一篇内的 token 高度相关（同一个池、同一种排版），
按条重抽会把 CI 压得过窄。
"""
from __future__ import annotations

import json
import math
import os
import random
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
B = 2000
SEED = 20261130
NUM = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")
FORMS = ("int", "1dp", "2dp", "3dp+")
NONINERT = {"total": 0, "inert": 0}
DIST_BINS = [0.0, 1e-9, 1e-6, 1e-4, 1e-2, 1e-1, 1.0, math.inf]


def form_of(tok: str) -> str:
    d = V._written_decimals(tok)
    return "int" if d <= 0 else ("1dp" if d == 1 else ("2dp" if d == 2 else "3dp+"))


def dist_bin(rel: float) -> int:
    for i in range(len(DIST_BINS) - 1):
        if DIST_BINS[i] <= rel < DIST_BINS[i + 1]:
            return i
    return len(DIST_BINS) - 2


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


def pool_dist(v: float, pool) -> float:
    if not pool:
        return math.inf
    m = min(abs(v - p) for p in pool)
    return m / max(abs(v), 1e-12)


def defect_value(r):
    """注入后承载缺陷的数值。unit 类只加词不改数，取 old。"""
    tok = r["new"] if r["kind"] != "unit" else r["old"]
    m = NUM.search(str(tok))
    if not m:
        return None
    try:
        return float(m.group(0))
    except ValueError:
        return None


def line_index(tex):
    idx = {}
    for off, l in _iter_lines(tex):
        s = l.strip()
        if s:
            idx.setdefault(s[:40], []).append((off, l))
    return idx


def _iter_lines(tex):
    off = 0
    for l in tex.splitlines():
        yield off, l
        off += len(l) + 1


def load_paper(p):
    root = os.path.join(CORPUS, p)
    if not os.path.isdir(root):
        return None
    files = [os.path.join(r, f) for r, _d, fs in os.walk(root)
             for f in sorted(fs) if f.endswith(".tex")]
    if not files:
        return None
    best, bestn = None, 0
    for x in files:
        nn = len(V.extract_numbers(open(x, encoding="utf-8", errors="replace").read()))
        if nn > bestn:
            best, bestn = x, nn
    if best is None:
        return None
    tex = open(best, encoding="utf-8", errors="replace").read()
    allt = "\n".join(open(x, encoding="utf-8", errors="replace").read() for x in files)
    return tex, tabular_numbers(allt)


def token_line_map(tex):
    """token 字面量 → extract_numbers 认定的那一行。位置因子用这个，不用字符串格式化。"""
    m = {}
    for tok, line in V.extract_numbers(tex):
        m.setdefault(str(tok), line)
    return m


def in_table_row(linemap, tok):
    line = linemap.get(str(tok))
    if line is None:
        return None            # 未定位，不计入
    return "&" in line or "\\\\" in line


def main() -> int:
    info = BASE["paper_info"]
    recs = BASE["records"]
    by_paper_rec = defaultdict(list)
    for r in recs:
        by_paper_rec[r["paper"]].append(r)

    # 逐篇：构造两臂的 (form, distbin, intable)
    arm = {}          # paper -> {"I": [...], "R": [...]}
    texs = {}
    print("逐篇构造两臂 …")
    for p in sorted(info):
        got = load_paper(p)
        if not got:
            continue
        tex, pool = got
        texs[p] = tex
        lm = token_line_map(tex)
        # 臂 I：注入后承载缺陷的 token 字面量
        # **排除 unit 类**：它只改量词不改数值，原值必然在池里 ⇒ 必然落进 <1e-9 箱。
        # 那是「值没变」的同义词，不是「注入值落回池里」。混进来会把 F2 的 TV 抬高，
        # 也会让「注入命中池」这个比例虚高（实测 20.6% → 5.6%）。
        I = []
        for r in by_paper_rec.get(p, []):
            if r["kind"] == "unit":
                continue
            v = defect_value(r)
            if v is None:
                continue
            lit = str(r["new"])
            lit_num = NUM.search(lit)
            lit_key = lit_num.group(0) if lit_num else lit
            try:
                ov = float(NUM.search(str(r.get("old", ""))).group(0))
                NONINERT["total"] += 1
                if abs(v - ov) < 1e-9:
                    NONINERT["inert"] += 1
            except (AttributeError, ValueError):
                pass
            ib = in_table_row(lm, lit_key)
            if ib is None:
                ib = in_table_row(lm, str(r.get("old", "")))
            I.append((form_of(lit_key), dist_bin(pool_dist(v, pool)),
                      ib if ib is not None else False))
        # 臂 R
        tr = V.trace(tex, [{"t": pool}])
        R = []
        for u in (tr.get("untraced") or []):
            tok = str(u.get("token"))
            try:
                v = float(tok)
            except ValueError:
                continue
            R.append((form_of(tok), dist_bin(pool_dist(v, pool)),
                      in_table_row(lm, tok) if in_table_row(lm, tok) is not None else False))
        arm[p] = {"I": I, "R": R}
        print("  %-14s I=%-4d R=%-5d" % (p, len(I), len(R)), flush=True)

    def dists(items):
        f = Counter(x[0] for x in items)
        d = Counter(x[1] for x in items)
        t = Counter(bool(x[2]) for x in items)
        n = max(1, len(items))
        return (dict((k, f.get(k, 0) / n) for k in FORMS),
                dict((k, d.get(k, 0) / n) for k in range(len(DIST_BINS) - 1)),
                dict((k, t.get(k, 0) / n) for k in (False, True)))

    def tv(p, q):
        keys = set(p) | set(q)
        return 0.5 * sum(abs(p.get(k, 0) - q.get(k, 0)) for k in keys)

    def factors(itemsI, itemsR):
        a1, a2, a3 = dists(itemsI)
        b1, b2, b3 = dists(itemsR)
        return tv(a1, b1), tv(a2, b2), tv(a3, b3)

    keys = [k for k in arm if arm[k]["I"] and arm[k]["R"]]
    allI = [x for k in keys for x in arm[k]["I"]]
    allR = [x for k in keys for x in arm[k]["R"]]
    print()
    print("两臂规模：I=%d 条 / R=%d 条 / 篇数=%d" % (len(allI), len(allR), len(keys)))
    f1, f2, f3 = factors(allI, allR)
    print()
    print("=" * 84)
    print("两臂分布距离（total variation）")
    print("=" * 84)
    print("  F1 形态      TV = %.4f" % f1)
    print("  F2 池距离    TV = %.4f" % f2)
    print("  F3 表格位置  TV = %.4f" % f3)

    print()
    print("  逐因子分布")
    a1, a2, a3 = dists(allI)
    b1, b2, b3 = dists(allR)
    print("  %-8s %-10s %-10s" % ("形态", "臂I", "臂R"))
    for k in FORMS:
        print("  %-8s %-10.4f %-10.4f" % (k, a1.get(k, 0), b1.get(k, 0)))
    print("  %-12s %-10s %-10s" % ("池距离(量级)", "臂I", "臂R"))
    for i in range(len(DIST_BINS) - 1):
        hi = DIST_BINS[i + 1]
        lab = "%.0e" % hi if hi != math.inf else "inf"
        print("  <%-11s %-10.4f %-10.4f" % (lab, a2.get(i, 0), b2.get(i, 0)))
    print()
    if NONINERT["total"]:
        r0 = NONINERT["inert"] / NONINERT["total"]
        print("  注入惯量（非 unit 类里，注入后数值与原值相同）: %d / %d = %.1f%%"
              % (NONINERT["inert"], NONINERT["total"], 100*r0))
        print("    ⇒ 这部分注入不携带任何数值改动，对「注入有效」是反证；须在论文里单列。")
    print("  %-12s %-10s %-10s" % ("表格行内", "臂I", "臂R"))
    for k in (False, True):
        print("  %-11s %-10.4f %-10.4f" % (k, a3.get(k, 0), b3.get(k, 0)))

    # bootstrap（按篇）
    rng = random.Random(SEED)
    bs = {"F1": [], "F2": [], "F3": []}
    for _ in range(B):
        pick = [rng.choice(keys) for _ in keys]
        I = [x for k in pick for x in arm[k]["I"]]
        R = [x for k in pick for x in arm[k]["R"]]
        if not I or not R:
            continue
        g1, g2, g3 = factors(I, R)
        bs["F1"].append(g1)
        bs["F2"].append(g2)
        bs["F3"].append(g3)

    def ci(xs):
        xs = sorted(xs)
        return (round(xs[int(0.025 * len(xs))], 4),
                round(xs[int(0.975 * len(xs)) - 1], 4))

    print()
    print("=" * 84)
    print("bootstrap 95%% CI（按篇重抽，B=%d）" % B)
    print("=" * 84)
    out = {}
    for k, v, lab in (("F1", f1, "形态"), ("F2", f2, "池距离"), ("F3", f3, "表格位置")):
        lo, hi = ci(bs[k])
        spans0 = lo <= 0 <= hi
        out[k] = dict(label=lab, tv=round(v, 4), ci95=[lo, hi], covers_zero=spans0)
        print("  %-6s %-8s TV=%.4f  CI [%.4f, %.4f]  %s"
              % (k, lab, v, lo, hi, "**跨 0（不可区分）**" if spans0 else "显著 > 0"))

    tot = f1 + f2 + f3
    print()
    print("=" * 84)
    print("三因子贡献占比（TV 归一）")
    print("=" * 84)
    for k, v, lab in (("F1", f1, "形态"), ("F2", f2, "池距离"), ("F3", f3, "表格位置")):
        print("  %-6s %-8s %5.1f%%" % (k, lab, 100.0 * v / tot if tot else 0))
        out[k]["share"] = round(v / tot, 4) if tot else None
    print("  ΣTV = %.4f" % tot)

    print()
    print("=" * 84)
    print("K3 判据")
    print("=" * 84)
    allzero = all(x["covers_zero"] for x in out.values())
    if allzero:
        print("  三项 CI 全跨 0 ⇒ 两臂在现有样本量下**不可区分**")
        print("  ⇒ 按 K3：不得写成「注入有效」或「注入可以外推」，只能写「不可区分」")
    else:
        big = [k for k, x in out.items() if not x["covers_zero"]]
        print("  三项里 %d 项显著 > 0（%s）⇒ 两臂在这些因子上可区分" % (len(big), ", ".join(big)))
        print("  ⇒ 论文必须报这三个 TV 作为「注入≠真实」的量化，而不是只写进 Limitations")
    print("  注意：「不可区分」只否定差异的存在性，不证明两臂等价——")
    print("        样本量下 CI 宽，等价性需要 equivalence test（TOST），本轮未做。")

    res = {"tau": TAU, "B": B, "seed": SEED, "n_papers": len(keys),
           "n_injection": len(allI), "n_real": len(allR),
           "factors": out, "sum_tv": round(tot, 4),
           "k3_all_cover_zero": allzero,
           "note": "不可区分 ≠ 等价；等价需 TOST，未做"}
    o = os.path.join(_dir_of('evidence'), "cross_arm.json")
    json.dump(res, open(o, "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=1)
    print()
    print("已写", o)
    return 0


if __name__ == "__main__":
    sys.exit(main())
