#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P3 扩样：30 篇 + 按篇 cluster bootstrap + PASS/FAIL 分组

复用 R25 修正后的正确逻辑（no_disc 命名 + 判定不取反）。
每篇 5 类 × 5 条 = 25 条；30 篇合计约 750 条。

输出：
  · 每篇一行进度（后台可看）
  · τ=0.9 的四段汇总
  · PASS / FAIL 分组
  · 按篇 cluster bootstrap（重抽篇，2000 次）的逃逸率 CI
"""
import bisect
import io
import json
import os
import random
import re
import sys
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
sys.path.insert(0, M)
import verify as V                                    # noqa: E402

EXT = os.path.join(M, "out", "external_corpus_extracted")
TAU = 0.9
EPS = 1e-12
NUM = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")
PER_KIND = 5
BOOT = 2000


def collect_tex(root):
    out = []
    for r, _d, fs in os.walk(root):
        for f in sorted(fs):
            if f.endswith(".tex"):
                out.append(os.path.join(r, f))
    return out


def tabular_numbers(tex):
    nums = []
    for m in re.finditer(
            r"\\begin\{(tabular|array|tabularx|longtable)\*?\}"
            r"(?:\{[^{}]*\})?(.*?)\\end\{\1\*?\}", tex, re.S):
        for mm in NUM.finditer(m.group(2)):
            try:
                nums.append(float(mm.group(0)))
            except ValueError:
                pass
    return nums


def make_has(pool):
    arr = sorted(pool)

    def has(x):
        for sc in (1.0, 100.0, 0.01):
            tgt = x / sc
            i = bisect.bisect_left(arr, tgt)
            for j in (i - 1, i, i + 1):
                if 0 <= j < len(arr) and abs(arr[j] - tgt) <= EPS:
                    return True
        return False
    return has


def untraced_tokens(tr):
    out = set()
    for u in (tr.get("untraced") or []):
        if isinstance(u, dict):
            for k in ("token", "tok", "value", "num"):
                if k in u:
                    out.add(str(u[k]))
                    break
        elif isinstance(u, (list, tuple)) and u:
            out.add(str(u[0]))
    return out


def find_token(tok, text):
    m = re.search(r"(?<![\w.])" + re.escape(tok) + r"(?![\w])", text)
    return (m.start(), m.end()) if m else (None, None)


# 候选（与 R23/R24 同判据）
cands = []
for p in sorted(os.listdir(EXT)):
    root = os.path.join(EXT, p)
    if not os.path.isdir(root):
        continue
    files = collect_tex(root)
    if not files:
        continue
    tex_all = "\n".join(io.open(x, encoding="utf-8", errors="replace").read()
                        for x in files)
    pool = tabular_numbers(tex_all)
    if len(pool) < 100:
        continue
    best, bestn = None, 0
    for x in files:
        tx = io.open(x, encoding="utf-8", errors="replace").read()
        nn = len(V.extract_numbers(tx))
        if nn > bestn:
            best, bestn = x, nn
    if best and bestn >= 40:
        cands.append((p, pool, best))

print("候选 %d 篇，全跑" % len(cands), flush=True)
print()

records = []
paper_info = {}
for idx, (p, pool, main) in enumerate(cands, 1):
    tex = io.open(main, encoding="utf-8", errors="replace").read()
    cand = V.extract_numbers(tex)
    has = make_has(pool)
    base = V.trace(tex, [{"t": pool}])
    br = base.get("traced_ratio", 1.0)
    bu = len(base.get("untraced") or [])
    paper_info[p] = dict(base_ratio=round(br, 6), base_untraced=bu,
                         pool=len(pool),
                         n=base.get("n_numbers", 0),
                         target=os.path.relpath(main, os.path.join(EXT, p)))
    n0 = len(records)

    def do_inject(kind, tok, ntok, ntex):
        c2 = V.extract_numbers(ntex)
        toks2 = set(t for t, _l in c2)
        tr = V.trace(ntex, [{"t": pool}])
        ut = untraced_tokens(tr)
        ratio = tr.get("traced_ratio", 1.0)
        newnum = ntok.split()[0]
        try:
            vn = float(newnum)
        except ValueError:
            vn = None
        d = V._written_decimals(newnum)
        step = 1.0 if d == 0 else 10 ** (-d)
        no_disc = (vn is not None and has(vn) and has(vn + step)
                   and has(vn - step))
        records.append(dict(paper=p, kind=kind, old=tok, new=ntok,
                            in_N=newnum in toks2, no_disc=bool(no_disc),
                            in_untraced=newnum in ut,
                            ratio_after=round(ratio, 6)))

    for kind in ("arith", "population", "fabricated", "unit"):
        done = 0
        for tok, _l in cand:
            if done >= PER_KIND:
                break
            if len(tok) > 8:
                continue
            s, e = find_token(tok, tex)
            if s is None:
                continue
            try:
                a = float(tok)
            except ValueError:
                continue
            if kind == "arith":
                ntok = "%g" % (a * 1.37)
                ntex = tex[:s] + ntok + tex[e:]
            elif kind == "population":
                ntok = "%g" % (a * 2 + 1)
                ntex = tex[:s] + ntok + tex[e:]
            elif kind == "fabricated":
                ntok = "8317" if 8317.0 not in set(pool) else "%g" % (a + 3.71)
                ntex = tex[:s] + ntok + tex[e:]
            else:
                ntok = tok + " occurrences"
                ntex = tex[:e] + " occurrences" + tex[e:]
            if ntex == tex:
                continue
            do_inject(kind, tok, ntok, ntex)
            done += 1

    done = 0
    for m in re.finditer(r"\b(19|20)(\d{2})\b", tex):
        if done >= PER_KIND:
            break
        y = int(m.group(0))
        if not (1990 <= y <= 2026):
            continue
        ntok = str(y + 7)
        ntex = tex[:m.start()] + ntok + tex[m.end():]
        do_inject("temporal", str(y), ntok, ntex)
        done += 1

    print("[%2d/%d] %-14s pool=%-5d N=%-4d base=%.4f unt=%-3d inj=%d"
          % (idx, len(cands), p, len(pool), paper_info[p]["n"], br, bu,
             len(records) - n0), flush=True)

print()
print("=" * 96)
print("汇总（τ = %.1f）" % TAU)
print("=" * 96)


def judge(r, tau):
    if not r["in_N"]:
        return "E_cov"
    if r["no_disc"]:
        return "E_disc"
    if not r["in_untraced"]:
        return "E_det"
    if r["ratio_after"] < tau:
        return "detected"
    return "E_abs"


for r in records:
    r["stage"] = judge(r, TAU)

n = len(records)
st = Counter(r["stage"] for r in records)
for k in ("E_cov", "E_disc", "E_det", "E_abs", "detected"):
    if st.get(k):
        print("  %-9s %4d  (%.1f%%)" % (k, st[k], 100.0 * st[k] / n))
esc = sum(v for k, v in st.items() if k.startswith("E_"))
print()
print("  逃逸 %d/%d = %.1f%%" % (esc, n, 100.0 * esc / n))

# PASS / FAIL 分组
pass_p = [k for k, v in paper_info.items() if v["base_ratio"] >= TAU]
fail_p = [k for k, v in paper_info.items() if v["base_ratio"] < TAU]
print()
print("  基线 PASS：%d 篇；FAIL：%d 篇" % (len(pass_p), len(fail_p)))
for lbl, ps in (("PASS", pass_p), ("FAIL", fail_p)):
    rs = [r for r in records if r["paper"] in ps]
    if not rs:
        continue
    c = Counter(r["stage"] for r in rs)
    e = sum(v for k, v in c.items() if k.startswith("E_"))
    print("    %s（%d 篇 %d 条）：逃逸 %.1f%%  %s"
          % (lbl, len(ps), len(rs), 100.0 * e / len(rs), dict(c)))

# 按类型
print()
print("  按类型：")
for kind in ("arith", "population", "fabricated", "unit", "temporal"):
    rs = [r for r in records if r["kind"] == kind]
    if not rs:
        continue
    c = Counter(r["stage"] for r in rs)
    e = sum(v for k, v in c.items() if k.startswith("E_"))
    print("    %-11s n=%-4d 逃逸 %5.1f%%  %s"
          % (kind, len(rs), 100.0 * e / len(rs), dict(c)))

# 按篇 cluster bootstrap
print()
print("=" * 96)
print("按篇 cluster bootstrap（B=%d）" % BOOT)
print("=" * 96)
by_paper = {}
for r in records:
    by_paper.setdefault(r["paper"], []).append(r)
keys = list(by_paper)
rng = random.Random(20261129)
esc_bs, pass_esc_bs = [], []
pass_set = set(pass_p)
for _ in range(BOOT):
    pick = [rng.choice(keys) for _ in keys]
    rs = []
    for k in pick:
        rs.extend(by_paper[k])
    e = sum(1 for r in rs if r["stage"].startswith("E_"))
    esc_bs.append(e / len(rs) if rs else 0)
    rsp = [r for r in rs if r["paper"] in pass_set]
    if rsp:
        ep = sum(1 for r in rsp if r["stage"].startswith("E_"))
        pass_esc_bs.append(ep / len(rsp))
esc_bs.sort()
print("  全样本逃逸率：点估计 %.1f%%  95%% CI [%.1f%%, %.1f%%]"
      % (100.0 * esc / n, 100 * esc_bs[int(0.025 * BOOT)],
         100 * esc_bs[int(0.975 * BOOT) - 1]))
if pass_esc_bs:
    pass_esc_bs.sort()
    print("  PASS 组逃逸率：点估计 %.1f%%  95%% CI [%.1f%%, %.1f%%]"
          % (100.0 * sum(1 for r in records
                         if r["paper"] in pass_set
                         and r["stage"].startswith("E_"))
             / max(1, sum(1 for r in records if r["paper"] in pass_set)),
             100 * pass_esc_bs[int(0.025 * len(pass_esc_bs))],
             100 * pass_esc_bs[int(0.975 * len(pass_esc_bs)) - 1]))

json.dump(dict(n_papers=len(cands), n_records=n, tau=TAU,
               paper_info=paper_info,
               stages=dict(st),
               escape=round(esc / n, 4),
               pass_papers=pass_p, fail_papers=fail_p,
               boot_ci=[round(esc_bs[int(0.025 * BOOT)], 4),
                        round(esc_bs[int(0.975 * BOOT) - 1], 4)],
               boot_pass_ci=([round(pass_esc_bs[int(0.025 * len(pass_esc_bs))], 4),
                              round(pass_esc_bs[int(0.975 * len(pass_esc_bs)) - 1], 4)]
                             if pass_esc_bs else None),
               records=records),
          io.open(os.path.join(M, "out", "p3_30papers.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/p3_30papers.json")
