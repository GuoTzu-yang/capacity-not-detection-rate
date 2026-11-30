#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P3 v3：扩到 8 篇 + 干净对照（误报率）

v2 已在一篇（2004.14974）上跑通 20 条注入，四段：
  E_cov 10% / E_disc 20% / E_det 20% / E_abs 50%

v3 做三件事：
  1. 扩到 8 篇（每篇同一流程：全局池 → 选 token 最多的文件 → 5 类注入）
  2. **干净对照**：每篇未注入时跑一次 trace，记录 untraced 数与 traced_ratio
     ⇒ 这是误报率的分母（门在无缺陷文档上标了多少）
  3. 报四段的跨篇分布，检验 E_abs 是否稳定占多数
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
TAU = 0.9
EPS = 1e-12
NUM = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")
N_PAPERS = 8
PER_KIND = 5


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
    """键名是 token（第 35 次错误修过）"""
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


# 候选论文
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
        cands.append((p, root, pool, best, bestn))

print("候选论文：%d 篇（池≥100 且单文件 token≥40）" % len(cands))
print("取前 %d 篇" % min(N_PAPERS, len(cands)))
print()

all_res = []
paper_rows = []
for p, root, pool, main, n_main in cands[:N_PAPERS]:
    tex = io.open(main, encoding="utf-8", errors="replace").read()
    cand = V.extract_numbers(tex)
    has = make_has(pool)

    # 干净对照
    base = V.trace(tex, [{"t": pool}])
    base_ratio = base.get("traced_ratio", 1.0)
    base_unt = len(base.get("untraced") or [])
    base_n = base.get("n_numbers", 0)

    rows = []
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
            if newnum not in toks2:
                stage = "E_cov"
            elif vn is not None and has(vn) and has(vn + step) and has(vn - step):
                stage = "E_disc"
            elif newnum not in ut:
                stage = "E_det"
            elif ratio >= TAU:
                stage = "E_abs"
            else:
                stage = "detected"
            rows.append(dict(paper=p, kind=kind, old=tok, new=ntok,
                             stage=stage, ratio=round(ratio, 4)))
            done += 1

    # temporal
    done = 0
    for m in re.finditer(r"\b(19|20)(\d{2})\b", tex):
        if done >= PER_KIND:
            break
        y = int(m.group(0))
        if not (1990 <= y <= 2026):
            continue
        ntex = tex[:m.start()] + str(y + 7) + tex[m.end():]
        c2 = V.extract_numbers(ntex)
        toks2 = set(t for t, _l in c2)
        tr = V.trace(ntex, [{"t": pool}])
        ut = untraced_tokens(tr)
        ratio = tr.get("traced_ratio", 1.0)
        newnum = str(y + 7)
        if newnum not in toks2:
            stage = "E_cov"
        elif newnum not in ut:
            stage = "E_det"
        elif ratio >= TAU:
            stage = "E_abs"
        else:
            stage = "detected"
        rows.append(dict(paper=p, kind="temporal", old=str(y), new=newnum,
                         stage=stage, ratio=round(ratio, 4)))
        done += 1

    all_res.extend(rows)
    c = Counter(r["stage"] for r in rows)
    paper_rows.append(dict(paper=p, pool=len(pool), n=base_n,
                           base_ratio=round(base_ratio, 4),
                           base_untraced=base_unt,
                           n_inj=len(rows), stages=dict(c)))
    print("%-14s 池=%-5d N=%-4d 基线ratio=%.4f 基线untraced=%-2d 注入=%-3d  %s"
          % (p, len(pool), base_n, base_ratio, base_unt, len(rows), dict(c)))

print()
print("=" * 96)
print("干净对照（误报率）")
print("=" * 96)
fp = sum(r["base_untraced"] for r in paper_rows)
fpn = sum(r["n"] for r in paper_rows)
print("  未注入时被标的 token：%d / %d = %.3f%%" % (fp, fpn,
                                                   100.0 * fp / fpn if fpn else 0))
print("  基线 traced_ratio：中位 %.4f"
      % sorted(r["base_ratio"] for r in paper_rows)[len(paper_rows) // 2])
print()
if fp == 0:
    print("  ⇒ 误报率 0（门在干净文档上不标任何 token）")
    print("  ⇒ 因此后面 E_abs / E_det 的归因不受误报污染")
else:
    print("  ⇒ 有误报，须在 E_abs 里扣除")

print()
print("=" * 96)
print("四段归因（%d 篇，%d 条注入）" % (len(paper_rows), len(all_res)))
print("=" * 96)
c = Counter(r["stage"] for r in all_res)
n = len(all_res)
for k in ("E_cov", "E_disc", "E_det", "E_abs", "detected"):
    if c.get(k):
        print("  %-9s %3d  (%.1f%%)" % (k, c[k], 100.0 * c[k] / n))
esc = sum(v for k, v in c.items() if k.startswith("E_"))
print()
print("  逃逸 %d/%d = %.1f%%" % (esc, n, 100.0 * esc / n if n else 0))

print()
print("  按类型：")
for kind in ("arith", "population", "fabricated", "unit", "temporal"):
    rs = [r for r in all_res if r["kind"] == kind]
    if not rs:
        continue
    cc = Counter(r["stage"] for r in rs)
    e = sum(v for k, v in cc.items() if k.startswith("E_"))
    print("    %-11s n=%-3d 逃逸=%-3d %5.1f%%   %s"
          % (kind, len(rs), e, 100.0 * e / len(rs), dict(cc)))

print()
print("=" * 96)
print("Go/No-Go（先写好的判据）")
print("=" * 96)
cov_n = len({r["kind"] for r in all_res})
print("  K4 类别覆盖：%d/5 类可构造 %s" % (cov_n,
                                        "✔" if cov_n >= 3 else "✘ 触发"))
abs_frac = c.get("E_abs", 0) / n if n else 0
print("  K3 是否所有层都 ≈100%% 检出：逃逸率 %.1f%% %s"
      % (100.0 * esc / n, "✘ 未触发（有差异可报）" if esc / n > 0.3
         else "⚠ 需看"))
print("  E_abs 占比：%.1f%% %s" % (100 * abs_frac,
                                  "✔ 吸收是主要渠道" if abs_frac >= 0.3
                                  else "⚠ 不是主要渠道"))

json.dump(dict(papers=paper_rows, results=all_res,
               stages=dict(c), n=n, escape=esc,
               clean_fp=fp, clean_n=fpn,
               base_ratio_median=sorted(r["base_ratio"]
                                        for r in paper_rows)[len(paper_rows) // 2]),
          io.open(os.path.join(M, "out", "p3_inject_v3.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/p3_inject_v3.json")
