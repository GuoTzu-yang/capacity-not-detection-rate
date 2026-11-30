#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P4：阈值吸收曲线 A(τ) 与 E(τ)

设计（先写死）：
  容差 tol ∈ {0.02, 0.05, 0.10, 0.20, 0.50}
  ⇒ pass 阈值 τ = 1 - tol ∈ {0.98, 0.95, 0.90, 0.80, 0.50}
  额外加 τ = 0.999（几乎零容差）作上界参照

对每个 τ，四段重判（按序，命中即止）：
  1. 若 not in_N                        ⇒ E_cov（与 τ 无关）
  2. 若 in_N and not has_disc            ⇒ E_disc（与 τ 无关）
  3. 若 has_disc and not in_untraced     ⇒ E_det（与 τ 无关）
  4. 若 in_untraced and ratio_after < τ  ⇒ detected（整篇红了，缺陷被连带抓）
  5. 若 in_untraced and ratio_after >= τ ⇒ E_abs（吸收）
  6. else                                ⇒ undetermined

为什么只重判 4–5：前三条的判据不含 τ。
"""
import bisect
import io
import json
import os
import re
import sys
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
sys.path.insert(0, M)
import verify as V                                    # noqa: E402

EXT = os.path.join(M, "out", "external_corpus_extracted")
EPS = 1e-12
NUM = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")
N_PAPERS = 8
PER_KIND = 5
TAUS = [(0.02, 0.98), (0.05, 0.95), (0.10, 0.90), (0.20, 0.80),
        (0.50, 0.50), (0.001, 0.999)]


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


# 选篇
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

print("候选 %d 篇，取前 %d" % (len(cands), min(N_PAPERS, len(cands))))
print()

records = []          # 每条注入的完整事实
paper_base = {}       # paper -> base_ratio
for p, pool, main in cands[:N_PAPERS]:
    tex = io.open(main, encoding="utf-8", errors="replace").read()
    cand = V.extract_numbers(tex)
    has = make_has(pool)
    base = V.trace(tex, [{"t": pool}])
    paper_base[p] = base.get("traced_ratio", 1.0)

    def do_inject(kind, tok, s, e, ntok, ntex):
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
        in_N = newnum in toks2
        # 注意命名：no_disc = 「无判别力」（a 的 ±step 都在池里）。
        # 第 36 次错误：原名 has_disc 但算的是「无判别力」，判定处又取反了一次。
        no_disc = (vn is not None and has(vn) and has(vn + step)
                   and has(vn - step))
        in_unt = newnum in ut
        records.append(dict(paper=p, kind=kind, old=tok, new=ntok,
                            in_N=in_N, no_disc=bool(no_disc),
                            in_untraced=bool(in_unt),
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
            do_inject(kind, tok, s, e, ntok, ntex)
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
        do_inject("temporal", str(y), m.start(), m.end(), ntok, ntex)
        done += 1

print("记录：%d 条注入，%d 篇" % (len(records), len(paper_base)))
print()

# 每个 τ 重判
print("=" * 100)
print("阈值吸收曲线")
print("=" * 100)
print("  tol    τ      篇PASS  n_PASS  E_cov  E_disc  E_det  E_abs  det   逃逸%   P(E_abs|PASS)")
print("  " + "-" * 92)
curve = []
for tol, tau in TAUS:
    pass_p = [k for k, v in paper_base.items() if v >= tau]
    stages = Counter()
    rows_pass = 0
    for r in records:
        if not r["in_N"]:
            st = "E_cov"
        elif r["no_disc"]:
            st = "E_disc"
        elif not r["in_untraced"]:
            st = "E_det"
        elif r["ratio_after"] < tau:
            st = "detected"
        else:
            st = "E_abs"
        stages[st] += 1
        if st == "E_abs":
            rows_pass += 1
    n = len(records)
    esc = sum(v for k, v in stages.items() if k.startswith("E_"))
    pa = rows_pass / sum(1 for r in records if r["paper"] in pass_p) \
        if sum(1 for r in records if r["paper"] in pass_p) else 0
    curve.append(dict(tol=tol, tau=tau, n_pass=len(pass_p),
                      stages=dict(stages),
                      escape=round(esc / n, 4) if n else 0,
                      p_abs_given_pass=round(pa, 4)))
    print("  %.3f  %.3f  %5d  %5d  %5d  %6d  %5d  %5d  %4d  %6.1f%%   %.3f"
          % (tol, tau, len(pass_p), len(pass_p), stages.get("E_cov", 0),
             stages.get("E_disc", 0), stages.get("E_det", 0),
             stages.get("E_abs", 0), stages.get("detected", 0),
             100.0 * esc / n if n else 0, pa))

print()
print("=" * 100)
print("读图")
print("=" * 100)
print("  τ 越大（容差越小）⇒")
print("    · P(基线 PASS) 应**下降**（更多篇被判红）")
print("    · E_abs 应**下降**（吸收机会减少）")
print("    · detected 应**上升**（更多缺陷被连带抓）")
print("    · 逃逸率应**下降**")
print()
mono_esc = all(curve[i]["escape"] >= curve[i + 1]["escape"]
               for i in range(len(curve) - 1) if curve[i]["tau"] < curve[i + 1]["tau"])
print("  逃逸率是否随 τ 单调下降：%s" % ("✔ 是" if mono_esc else "✘ 否"))
abs_list = [c["stages"].get("E_abs", 0) for c in curve]
print("  E_abs 序列：%s" % abs_list)
pa_list = [c["p_abs_given_pass"] for c in curve]
print("  P(E_abs|PASS) 序列：%s" % pa_list)
print()
if len(set(abs_list)) == 1:
    print("  ⇒ E_abs 完全不随 τ 变：说明该池里所有篇的 ratio 都在同一侧")
else:
    print("  ⇒ E_abs 随 τ 变：吸收规模由阈值决定，可画成函数")

json.dump(dict(paper_base={k: round(v, 6) for k, v in paper_base.items()},
               records=records, curve=curve,
               mono_escape=mono_esc),
          io.open(os.path.join(M, "out", "p4_tau_curve.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/p4_tau_curve.json")
