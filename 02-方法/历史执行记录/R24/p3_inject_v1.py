#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P3 第一版：在一篇外部论文上做 5 类注入，验证四段归因流程

四段归因（互斥，按序判定）：
  1. E_cov  : 注入后的 token 不在 N 里（被 E1–E9 排除）
  2. E_disc : token 在 N 里，但无判别力（最小改动也在池里）
  3. E_det  : 有判别力，但门没把它标为 untraced
  4. E_abs  : 门标了它，但整篇 traced_ratio >= τ ⇒ 整篇 PASS
  5. 否则   : 检出（逃逸 = 0）

关键设计决定（先写下来，不许后移）：
  · τ = 0.9（SPEC S4）
  · 「检出」判据：注入后的 token 出现在 V.trace() 的 untraced 列表里
  · 「吸收」判据：整篇 traced_ratio >= τ
  · 池 = 该论文自己的 tabular 数字（R23 已证可行）
"""
import bisect
import io
import json
import os
import re
import sys

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
sys.path.insert(0, M)
import verify as V                                    # noqa: E402

EXT = os.path.join(M, "out", "external_corpus_extracted")
TAU = 0.9
EPS = 1e-12
NUM = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")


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
            r"(?:\{[^{}]*\})?(.*?)\\end\{\1\*?\}",
            tex, re.S):
        for mm in NUM.finditer(m.group(2)):
            try:
                nums.append(float(mm.group(0)))
            except ValueError:
                pass
    return nums


def make_has(pool, allow_scale):
    arr = sorted(pool)

    def has(x):
        for sc in ((1.0, 100.0, 0.01) if allow_scale else (1.0,)):
            tgt = x / sc
            i = bisect.bisect_left(arr, tgt)
            for j in (i - 1, i, i + 1):
                if 0 <= j < len(arr) and abs(arr[j] - tgt) <= EPS:
                    return True
        return False
    return has


# ── 选一篇有 tabular 的 ──
papers = sorted(os.listdir(EXT))
aid = None
for p in papers:
    root = os.path.join(EXT, p)
    if not os.path.isdir(root):
        continue
    files = collect_tex(root)
    if not files:
        continue
    tex = "\n".join(io.open(x, encoding="utf-8", errors="replace").read()
                    for x in files)
    if len(tabular_numbers(tex)) >= 50:
        aid = p
        break
if not aid:
    print("✘ 找不到有 tabular 的论文")
    raise SystemExit(1)

root = os.path.join(EXT, aid)
files = collect_tex(root)
print("用论文：%s（%d 个 .tex）" % (aid, len(files)))
main = max(files, key=lambda x: os.path.getsize(x))
tex = io.open(main, encoding="utf-8", errors="replace").read()
print("主文件：%s（%d 字符）" % (os.path.relpath(main, root), len(tex)))

pool = tabular_numbers(tex)
print("池（tabular 数字）：%d" % len(pool))
cand = V.extract_numbers(tex)
print("N（正文 token）：%d" % len(cand))
print()

has_scale = make_has(pool, True)
has_strict = make_has(pool, False)


def find_token(tok_str, text):
    """找 token 在 text 里的位置（第 i 次出现）"""
    for m in re.finditer(r"(?<![\w.])" + re.escape(tok_str) + r"(?![\w])",
                         text):
        return m.start(), m.end()
    return None, None


# ── 构造 5 类注入 ──
def build_injections(tex, cand, pool):
    """返回 [(kind, tok_orig, tok_new, new_tex, pos)]"""
    out = []
    # 取几个可用的 token
    poolset = set(pool)
    usable = [(t, l) for t, l in cand if len(t) <= 8]
    if len(usable) < 10:
        return out

    # 1) arith：把一个数改成 ×1.37（与任何地方都不符）
    for tok, line in usable:
        try:
            a = float(tok)
        except ValueError:
            continue
        if a == 0:
            continue
        new = a * 1.37
        newtok = ("%g" % new)
        s, e = find_token(tok, tex)
        if s is None:
            continue
        out.append(("arith", tok, newtok, tex[:s] + newtok + tex[e:], s))
        break

    # 2) unit：在一个 "N %" 后面插 occurrences（量词歧义）
    for tok, line in usable:
        if not tok.endswith("%"):
            continue
        s, e = find_token(tok, tex)
        if s is None:
            continue
        out.append(("unit", tok, tok + " occurrences",
                    tex[:e] + " occurrences" + tex[e:], s))
        break

    # 3) population：把 "of <num>" 里的 num 改成 2 倍
    for tok, line in usable:
        try:
            a = float(tok)
        except ValueError:
            continue
        newtok = "%g" % (a * 2 + 1)
        s, e = find_token(tok, tex)
        if s is None:
            continue
        out.append(("population", tok, newtok,
                    tex[:s] + newtok + tex[e:], s))
        break

    # 4) temporal：找四位数年份改成 +7
    for m in re.finditer(r"\b(19|20)(\d{2})\b", tex):
        y = int(m.group(0))
        if 1990 <= y <= 2026:
            out.append(("temporal", m.group(0), str(y + 7),
                        tex[:m.start()] + str(y + 7) + tex[m.end():],
                        m.start()))
            break

    # 5) fabricated：插一个池里绝不存在的数（8317）
    for tok, line in usable:
        s, e = find_token(tok, tex)
        if s is None:
            continue
        if 8317 in poolset:
            continue
        out.append(("fabricated", tok, "8317",
                    tex[:s] + "8317" + tex[e:], s))
        break
    return out


injs = build_injections(tex, cand, pool)
print("=" * 84)
print("注入（%d 条）" % len(injs))
print("=" * 84)

results = []
for kind, tok_old, tok_new, new_tex, pos in injs:
    # 注入后的 N
    cand2 = V.extract_numbers(new_tex)
    toks2 = set(t for t, _l in cand2)
    # 注入后的 trace
    tr = V.trace(new_tex, [{"t": pool}])
    untraced = tr.get("untraced") or []
    untraced_toks = set()
    for u in untraced:
        if isinstance(u, dict):
            untraced_toks.add(str(u.get("tok") or ""))
        elif isinstance(u, (list, tuple)) and u:
            untraced_toks.add(str(u[0]))
    ratio = tr.get("traced_ratio", 1.0)

    # 四段归因
    newnum = tok_new.split()[0]
    try:
        vnew = float(newnum)
    except ValueError:
        vnew = None

    if newnum not in toks2:
        stage = "E_cov"
    elif vnew is not None and (has_scale(vnew)
                               and has_scale(vnew + (1.0 if "." not in newnum
                                                     else 10 ** (-V._written_decimals(newnum))))
                               and (has_scale(vnew - (1.0 if "." not in newnum
                                                      else 10 ** (-V._written_decimals(newnum)))))):
        stage = "E_disc"
    elif newnum not in untraced_toks and newnum not in [
            str(u)[:len(newnum)] for u in untraced]:
        stage = "E_det"
    elif ratio >= TAU:
        stage = "E_abs"
    else:
        stage = "detected"

    results.append(dict(kind=kind, old=tok_old, new=tok_new,
                        stage=stage, traced_ratio=round(ratio, 4),
                        n_after=len(cand2), n_untraced=len(untraced)))
    print("  %-11s %-10s → %-16s  %-9s  ratio=%.4f  untraced=%d"
          % (kind, tok_old, tok_new, stage, ratio, len(untraced)))

print()
print("=" * 84)
print("四段归因汇总")
print("=" * 84)
from collections import Counter
c = Counter(r["stage"] for r in results)
for k in ("E_cov", "E_disc", "E_det", "E_abs", "detected"):
    if c.get(k):
        print("  %-9s %d" % (k, c[k]))
n_esc = sum(v for k, v in c.items() if k.startswith("E_"))
print()
print("  逃逸 %d / 注入 %d = %.1f%%" % (n_esc, len(results),
                                      100.0 * n_esc / len(results) if results else 0))
print()
print("  ⇒ 若 E_abs 占多数，说明「被检出但整篇仍 PASS」是主要逃逸渠道。")

json.dump(dict(paper=aid, pool=len(pool), n_tokens=len(cand),
               tau=TAU, results=results, stages=dict(c)),
          io.open(os.path.join(M, "out", "p3_inject_v1.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/p3_inject_v1.json")
