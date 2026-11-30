#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""90_oracle_sample —— 实验 2（一）：分层抽样 + 生成**不含判定**的盲核表（v2）。

v1 的两处问题（已修）
  1. 行片段只给 `extract_numbers` 返回的行首 80 字符，token 可能落在片段之外
     （例：S004 tok=0.085，片段却是 `\\caption{\\textbf{`）。⇒ 改为定位整行并标出 token。
  2. ≥3dp 层「全取」使它在 100 条里占 26（真实占比 1.3%）。⇒ 记录每层真实总数，
     由 91 报**加权 precision**（按真实占比加权），并同时报未加权值。

oracle 是什么
-------------
`extract_numbers` 决定 N=232（内部）与每篇的分母。它的 precision 就是分母的可信度：
precision < 0.95 ⇒ N 被非主张污染 ⇒ A_cap 偏大 ⇒ k* 同向偏移（假阳性）。
"""
from __future__ import annotations

import csv
import json
import os
import random
import re
import sys

ARCH = _root()
sys.path.insert(0, os.path.join(ARCH, "02-方法", "核"))
import numeric_trace as V          # noqa: E402
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of

OUT = os.path.join(ARCH, "04-证据", "oracle")
INTERNAL = os.path.join(ARCH, "03-样本", "被审计报告", "paper.tex")
CORPUS = _dir_of('corpus')
SEED = 20261130
N_INT = 50
N_EXT = 50
NUM = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")


def form_of(tok: str) -> str:
    d = V._written_decimals(tok)
    return "int" if d <= 0 else ("1dp" if d == 1 else ("2dp" if d == 2 else "3dp+"))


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


def build_index(tex):
    """行首前缀 → [(行号, 整行)]，用于把 extract_numbers 的片段还原成整行。"""
    lines = tex.splitlines()
    idx = {}
    for i, l in enumerate(lines):
        s = l.strip()
        if not s:
            continue
        key = s[:40]
        idx.setdefault(key, []).append((i + 1, l))
    return idx


def locate(tok, line_prefix, idx, used):
    """找 token 所在整行。line_prefix 是 extract_numbers 给的行首 80 字符。"""
    p = (line_prefix or "").strip()
    cands = idx.get(p[:40], []) if p else []
    for i, l in cands:
        if (i, tok) in used:
            continue
        used.add((i, tok))
        return i, l
    # 兜底：全表搜含 tok 的行
    return 0, line_prefix


def snippet(line: str, tok: str, width: int = 60) -> str:
    """以 token 为中心取上下文，标出 token 位置。"""
    if not line:
        return ""
    pos = line.find(tok)
    if pos < 0:
        s = line.strip()
        return s[:150] + ("…" if len(s) > 150 else "")
    a = max(0, pos - width)
    b = min(len(line), pos + len(tok) + width)
    s = line[a:b].replace("\t", " ")
    pre = "…" if a > 0 else ""
    post = "…" if b < len(line) else ""
    return pre + s.strip() + post


def collect(tex, src, idx, used):
    items = []
    for tok, line_prefix in V.extract_numbers(tex):
        lineno, whole = locate(tok, line_prefix, idx, used)
        items.append(dict(src=src, tok=tok, form=form_of(tok), lineno=lineno,
                          snip=snippet(whole, tok) if whole else snippet(line_prefix, tok)))
    return items


def strat_pick(items, n, rng):
    by = {}
    for it in items:
        by.setdefault(it["form"], []).append(it)
    picked = []
    # 3dp+ 全取（但记下它被过采样）
    picked.extend(by.get("3dp+", []))
    plan = [("2dp", max(6, n // 7)), ("1dp", max(8, n // 4))]
    for f, q in plan:
        pool = by.get(f, [])
        if pool:
            picked.extend(rng.sample(pool, min(q, len(pool))))
    pool = by.get("int", [])
    rest = n - len(picked)
    if pool and rest > 0:
        picked.extend(rng.sample(pool, min(rest, len(pool))))
    allrest = [x for x in items if x not in picked]
    rng.shuffle(allrest)
    while len(picked) < n and allrest:
        picked.append(allrest.pop())
    return picked[:n]


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    rng = random.Random(SEED)

    # ── 内部 ──
    tex = open(INTERNAL, encoding="utf-8", errors="replace").read()
    idx = build_index(tex)
    used = set()
    ints = collect(tex, "内部/paper.tex", idx, used)
    int_dist = {}
    for it in ints:
        int_dist[it["form"]] = int_dist.get(it["form"], 0) + 1
    print("内部 N = %d  分布 %s" % (len(ints), int_dist))
    picked_int = strat_pick(ints, N_INT, rng)

    # ── 外部 ──
    per, ext_dist = {}, {}
    for p in sorted(os.listdir(CORPUS)):
        root = os.path.join(CORPUS, p)
        if not os.path.isdir(root):
            continue
        files = [os.path.join(r, f) for r, _d, fs in os.walk(root)
                 for f in sorted(fs) if f.endswith(".tex")]
        if not files:
            continue
        best, bestn = None, 0
        for x in files:
            nn = len(V.extract_numbers(open(x, encoding="utf-8", errors="replace").read()))
            if nn > bestn:
                best, bestn = x, nn
        if best is None or bestn < 40:
            continue
        t = open(best, encoding="utf-8", errors="replace").read()
        ii = collect(t, p, build_index(t), set())
        if ii:
            per[p] = ii
            for it in ii:
                ext_dist[it["form"]] = ext_dist.get(it["form"], 0) + 1
    print("外部可抽 %d 篇，N 合计 %d  分布 %s"
          % (len(per), sum(ext_dist.values()), ext_dist))

    # 篇级轮转，每轮每篇 1 个
    buckets = {p: list(v) for p, v in per.items()}
    for p in buckets:
        rng.shuffle(buckets[p])
    ext, r = [], 0
    order = sorted(buckets)
    while len(ext) < N_EXT and any(buckets[k] for k in order):
        p = order[r % len(order)]
        if buckets[p]:
            cand = buckets[p].pop()
            if cand["tok"] not in {x["tok"] + x["src"] for x in ext}:
                ext.append(cand)
        r += 1

    rows = picked_int + ext
    rng.shuffle(rows)
    for i, it in enumerate(rows, 1):
        it["id"] = "S%03d" % i

    manifest = {
        "seed": SEED, "n_internal": len(picked_int), "n_external": len(ext),
        "n_total": len(rows),
        "sample_form_counts": {f: sum(1 for x in rows if x["form"] == f)
                              for f in ("int", "1dp", "2dp", "3dp+")},
        "population_form_counts": {"internal": int_dist, "external": ext_dist},
        "oversampled": ["3dp+"],
        "rows": [dict(id=x["id"], src=x["src"], form=x["form"], tok=x["tok"],
                      lineno=x["lineno"]) for x in rows],
    }
    json.dump(manifest, open(os.path.join(OUT, "抽样清单.json"), "w",
                             encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=1)

    with open(os.path.join(OUT, "盲核表.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["编号", "来源", "形态", "token", "行号", "上下文", "判定(Y/N/U)", "理由(可空)"])
        for it in rows:
            w.writerow([it["id"], it["src"], it["form"], it["tok"], it["lineno"],
                        it["snip"], "", ""])

    with open(os.path.join(OUT, "盲核表.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("# oracle 盲核表（实验 2）\n\n")
        f.write("> **只填最后一列**，不要看 `抽样清单.json`，也不要看 `04-证据/主结果/`。\n\n")
        f.write("| 填什么 | 意思是 |\n|---|---|\n")
        f.write("| `Y` | 这确实是一个**数值主张**——作者在用它陈述某个结论或测量值 |\n")
        f.write("| `N` | 不是数值主张——版式参数、编号、年份、文献元数据、"
                "或只是行文里的普通数字 |\n")
        f.write("| `U` | 拿不准（请在理由列写一句为什么） |\n\n")
        f.write("共 **%d** 条：内部 %d / 外部 %d。判据：precision = Y / (Y+N)，"
                "**< 0.95 则停止一切基于该 oracle 的结论**。\n\n"
                % (len(rows), len(picked_int), len(ext)))
        f.write("> 抽样说明：`3dp+` 层被**有意过采样**（真实占比很低但最可能被判错），"
                "顺序已打乱，本表不含任何机器判定。\n\n")
        f.write("| 编号 | 来源 | 形态 | token | 上下文（token 居中） | 判定 | 理由 |\n")
        f.write("|---|---|---|---|---|---|---|\n")
        for it in rows:
            safe = (it["snip"] or "").replace("|", "\\|")
            f.write("| %s | %s | %s | `%s` | %s |  |  |\n"
                    % (it["id"], it["src"], it["form"], it["tok"], safe))

    print()
    print("抽样形态分布（过采样 3dp+）：%s" % manifest["sample_form_counts"])
    print("真实分布：内部 %s / 外部 %s" % (int_dist, ext_dist))
    for x in (盲核表_csv := os.path.join(OUT, "盲核表.csv"),
              os.path.join(OUT, "盲核表.md"),
              os.path.join(OUT, "抽样清单.json")):
        print("已写：%s" % x)
    return 0


if __name__ == "__main__":
    sys.exit(main())
