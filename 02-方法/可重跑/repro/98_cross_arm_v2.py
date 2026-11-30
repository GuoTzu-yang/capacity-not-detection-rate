#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""98_cross_arm_v2 —— 跨臂三因子重算（按双助手的两条硬要求加固）。

相对 95_cross_arm 的四处改动：
  1) **不再报 ΣTV 与占比**。全变差距离不可加，把三项相加再算占比隐含「三因子独立且效应可加」，
     这个假设没有检验过（对抗评审独立指出）。
  2) **臂标签置换检验**（equal-size label permutation，B=1000）：给「显著」一个名字，不裸奔。
     R 臂 9.7k vs I 臂 498，直接置换会被样本量差污染，所以先抽成等规模再置换。
  3) **R 臂子采样敏感性**：R 抽 498 重做 50 次，报 TV 的 min/median/max——
     否则「池距离占大头」可能是小样本正偏造成的伪影。
  4) **F3 映射敏感性**：token→行 有三种映射（首次/最频繁/末次），三种都报。

输出：04-证据/主结果/cross_arm_v2.json
"""
from __future__ import annotations

import io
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
BASE = json.load(io.open(os.path.join(ARCH, "04-证据", "基准副本", "p3_30papers.json"),
                         encoding="utf-8"))
TAU = 0.9
BPERM = 1000
BSUB = 50
SEED = 20261130
FORMS = ("int", "1dp", "2dp", "3dp+")
DIST_BINS = [0.0, 1e-9, 1e-6, 1e-4, 1e-2, 1e-1, 1.0, math.inf]
NUM = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")


def form_of(tok):
    d = V._written_decimals(tok)
    return "int" if d <= 0 else ("1dp" if d == 1 else ("2dp" if d == 2 else "3dp+"))


def dist_bin(rel):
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


def pool_dist(v, pool):
    if not pool:
        return math.inf
    return min(abs(v - p) for p in pool) / max(abs(v), 1e-12)


def line_map(tex, mode):
    """token → 行；mode ∈ {first, frequent, last}"""
    cnt = defaultdict(Counter)
    first, last = {}, {}
    for tok, line in V.extract_numbers(tex):
        t = str(tok)
        cnt[t][line] += 1
        first.setdefault(t, line)
        last[t] = line
    if mode == "first":
        return first
    if mode == "last":
        return last
    return {t: c.most_common(1)[0][0] for t, c in cnt.items()}


def in_table(lm, tok, fallback=None):
    """tok 是注入后构造的数字串，原文里往往不存在 → 退回 fallback（原始 token）。
    返回 None 表示「定位不到行」，要与「确定不在表格里（False）」区分开：
    把缺测当 False 会让臂 I 的表格比例恒为 0，F3 的 TV 会凭空变成「臂 R 的表格比例」。
    这正是本脚本 v1 的 bug（F3 因此从 0.096 掉到 0.019、置换检验 p=1.0）。"""
    line = lm.get(str(tok))
    if line is None and fallback is not None:
        line = lm.get(str(fallback))
    if line is None:
        return None
    return "&" in line or "\\\\" in line


def defect_value(r):
    tok = r["new"] if r["kind"] != "unit" else r["old"]
    m = NUM.search(str(tok))
    if not m:
        return None
    try:
        return float(m.group(0))
    except ValueError:
        return None


def load(p):
    root = os.path.join(CORPUS, p)
    files = [os.path.join(r, f) for r, _d, fs in os.walk(root)
             for f in sorted(fs) if f.endswith(".tex")]
    if not files:
        return None
    best, bn = None, 0
    for x in files:
        n = len(V.extract_numbers(io.open(x, encoding="utf-8", errors="replace").read()))
        if n > bn:
            best, bn = x, n
    if best is None:
        return None
    tex = io.open(best, encoding="utf-8", errors="replace").read()
    allt = "\n".join(io.open(x, encoding="utf-8", errors="replace").read() for x in files)
    return tex, tabular_numbers(allt)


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


def tv3(I, R):
    a, b = dists(I), dists(R)
    return [tv(a[i], b[i]) for i in range(3)]


def main() -> int:
    info = BASE["paper_info"]
    recs = BASE["records"]
    byrec = defaultdict(list)
    for r in recs:
        byrec[r["paper"]].append(r)

    print("构造两臂（臂 I 排除 unit 类，臂 R = 基线未溯源）…")
    arms = {}
    for p in sorted(info):
        got = load(p)
        if not got:
            continue
        tex, pool = got
        lm = {m: line_map(tex, m) for m in ("first", "frequent", "last")}
        I = []
        for r in byrec.get(p, []):
            if r["kind"] == "unit":
                continue
            v = defect_value(r)
            if v is None:
                continue
            lit = str(r["new"])
            mm = NUM.search(lit)
            key = mm.group(0) if mm else lit
            ib = in_table(lm["first"], key, r.get("old"))
            if ib is None:
                continue   # 定位不到就不计入，避免把缺测当成「不在表格」
            I.append((form_of(key), dist_bin(pool_dist(v, pool)), ib))
        tr = V.trace(tex, [{"t": pool}])
        R = []
        for u in (tr.get("untraced") or []):
            tok = str(u.get("token"))
            try:
                v = float(tok)
            except ValueError:
                continue
            ib2 = in_table(lm["first"], tok)
            if ib2 is None:
                continue
            R.append((form_of(tok), dist_bin(pool_dist(v, pool)), ib2))
        if I and R:
            arms[p] = dict(I=I, R=R, lm=lm, tex=tex, pool=pool)
        print("  %-14s I=%-4d R=%-5d" % (p, len(I), len(R)), flush=True)

    keys = sorted(arms)
    allI = [x for k in keys for x in arms[k]["I"]]
    allR = [x for k in keys for x in arms[k]["R"]]
    print()
    print("两臂规模：I=%d / R=%d / 篇=%d" % (len(allI), len(allR), len(keys)))

    obs = tv3(allI, allR)
    names = ["F1 形态", "F2 池距离", "F3 表格位置"]
    out = {"tau": TAU, "n_I": len(allI), "n_R": len(allR), "n_papers": len(keys),
           "note": "不报 ΣTV 与占比：TV 不可加", "observed": dict(zip(names, [round(x, 4) for x in obs]))}
    print()
    print("=" * 84)
    print("观测 TV（全量两臂，仅作参考；下面的检验用等规模样本）")
    print("=" * 84)
    for n, v in zip(names, obs):
        print("  %-12s %.4f" % (n, v))

    # ── ① 置换检验（等规模）──
    rng = random.Random(SEED)
    n_min = min(len(allI), len(allR))
    print()
    print("=" * 84)
    print("① 臂标签置换检验（等规模 n=%d，B=%d）" % (n_min, BPERM))
    print("=" * 84)
    Isub0 = rng.sample(allI, n_min)
    Rsub0 = rng.sample(allR, n_min)
    obs_eq = tv3(Isub0, Rsub0)
    null = [[], [], []]
    for _ in range(BPERM):
        pool_all = Isub0 + Rsub0
        rng.shuffle(pool_all)
        t = tv3(pool_all[:n_min], pool_all[n_min:])
        for i in range(3):
            null[i].append(t[i])
    perm = {}
    for i, n in enumerate(names):
        ge = sum(1 for x in null[i] if x >= obs_eq[i])
        p = (1 + ge) / (BPERM + 1)
        perm[n] = dict(tv_equal_size=round(obs_eq[i], 4), p_value=round(p, 4),
                       null_mean=round(sum(null[i]) / len(null[i]), 4),
                       null_p95=round(sorted(null[i])[int(0.95 * BPERM)], 4))
        print("  %-12s TV=%.4f  零分布均值=%.4f  P95=%.4f  p=%.4f  %s"
              % (n, obs_eq[i], perm[n]["null_mean"], perm[n]["null_p95"], p,
                 "显著" if p < 0.05 else "不显著"))
    out["permutation"] = perm

    # ── ② R 臂子采样敏感性 ──
    print()
    print("=" * 84)
    print("② R 臂子采样敏感性（R 抽 %d，重复 %d 次）" % (n_min, BSUB))
    print("=" * 84)
    rng2 = random.Random(SEED + 1)
    subs = [[], [], []]
    for _ in range(BSUB):
        Rs = rng2.sample(allR, n_min)
        t = tv3(allI if len(allI) <= n_min else rng2.sample(allI, n_min), Rs)
        for i in range(3):
            subs[i].append(t[i])
    sens = {}
    for i, n in enumerate(names):
        xs = sorted(subs[i])
        sens[n] = dict(min=round(xs[0], 4), median=round(xs[len(xs) // 2], 4),
                       max=round(xs[-1], 4))
        print("  %-12s min=%.4f  中位=%.4f  max=%.4f" % (n, xs[0], xs[len(xs) // 2], xs[-1]))
    out["subsample_sensitivity"] = sens

    # ── ③ F3 映射敏感性 ──
    print()
    print("=" * 84)
    print("③ F3 表格位置的映射敏感性（三种 token→行 映射）")
    print("=" * 84)
    f3 = {}
    for mode in ("first", "frequent", "last"):
        I2, R2 = [], []
        for k in keys:
            a = arms[k]
            for r in byrec.get(k, []):
                if r["kind"] == "unit":
                    continue
                v = defect_value(r)
                if v is None:
                    continue
                lit = str(r["new"])
                mm = NUM.search(lit)
                key = mm.group(0) if mm else lit
                ib = in_table(a["lm"][mode], key, r.get("old"))
                if ib is None:
                    continue
                I2.append((form_of(key), dist_bin(pool_dist(v, a["pool"])), ib))
            tr = V.trace(a["tex"], [{"t": a["pool"]}])
            for u in (tr.get("untraced") or []):
                tok = str(u.get("token"))
                try:
                    v = float(tok)
                except ValueError:
                    continue
                ib2 = in_table(a["lm"][mode], tok)
                if ib2 is None:
                    continue
                R2.append((form_of(tok), dist_bin(pool_dist(v, a["pool"])), ib2))
        t = tv3(I2, R2)
        f3[mode] = round(t[2], 4)
        print("  %-10s F3 TV = %.4f" % (mode, t[2]))
    out["f3_mapping_sensitivity"] = f3
    print("  ⇒ 三种映射下 F3 的取值区间 [%.4f, %.4f]，跨度 %.4f"
          % (min(f3.values()), max(f3.values()), max(f3.values()) - min(f3.values())))

    o = os.path.join(_dir_of('evidence'), "cross_arm_v2.json")
    json.dump(out, io.open(o, "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=1)
    print()
    print("已写", o)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
