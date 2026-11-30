#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P3 v2：修 v1 的三个错

v1 的错：
  1. 池只从「最大的 .tex」抽 ⇒ 0 个（tabular 在别的文件）
  2. 注入目标也选了最大文件 ⇒ 只有 17 个 token，统计无意义
  3. ratio=0 导致四段归因全落到 E_det

v2 的改正：
  1. 池 = **全部** .tex 的 tabular 数字
  2. 注入目标 = **数字最多**的那个 .tex
  3. N = 该文件的 token（这才是被注入的文档）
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


# 选一篇：池 ≥100 且某文件 token ≥40
chosen = None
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
        chosen = (p, root, files, pool, best, bestn, tex_all)
        break

if not chosen:
    print("✘ 找不到满足条件（池≥100 且单文件 token≥40）的论文")
    raise SystemExit(1)

p, root, files, pool, main, n_main, tex_all = chosen
print("论文：%s（%d 个 .tex）" % (p, len(files)))
print("池（全部文件的 tabular）：%d 个数" % len(pool))
print("注入目标：%s（%d 个 token）" % (os.path.relpath(main, root), n_main))
tex = io.open(main, encoding="utf-8", errors="replace").read()
cand = V.extract_numbers(tex)
print()

has_s = make_has(pool, True)
has_t = make_has(pool, False)
base = V.trace(tex, [{"t": pool}])
print("基线：traced_ratio=%.4f  untraced=%d  N=%d"
      % (base.get("traced_ratio", -1), len(base.get("untraced") or []),
         base.get("n_numbers", -1)))
print()


def find_token(tok, text):
    m = re.search(r"(?<![\w.])" + re.escape(tok) + r"(?![\w])", text)
    return (m.start(), m.end()) if m else (None, None)


def untraced_tokens(tr):
    """V.trace 的 untraced 是 [{'token': ..., 'line': ...}] —— 键名是 token，不是 tok。
    第 35 次错误：我按 tok 取，全部取空 ⇒ E_det 被高估。"""
    out = set()
    for u in (tr.get("untraced") or []):
        if isinstance(u, dict):
            for k in ("token", "tok", "value", "num"):
                if k in u:
                    out.add(str(u[k]))
                    break
        elif isinstance(u, (list, tuple)) and u:
            out.add(str(u[0]))
        else:
            m = re.match(r"[+-]?\d+(?:\.\d+)?", str(u))
            if m:
                out.add(m.group(0))
    return out


def perturb(kind, tok, tex, pool):
    """按类型构造改后的 (newtok, new_tex, pos)"""
    s, e = find_token(tok, tex)
    if s is None:
        return None
    try:
        a = float(tok)
    except ValueError:
        return None
    if kind == "arith":
        ntok = "%g" % (a * 1.37)
        return ntok, tex[:s] + ntok + tex[e:], s
    if kind == "population":
        ntok = "%g" % (a * 2 + 1)
        return ntok, tex[:s] + ntok + tex[e:], s
    if kind == "fabricated":
        if 8317.0 in set(pool):
            ntok = "%g" % (a + 3.71)
        else:
            ntok = "8317"
        return ntok, tex[:s] + ntok + tex[e:], s
    if kind == "unit":
        return tok + " occurrences", tex[:e] + " occurrences" + tex[e:], s
    return None


results = []
for kind in ("arith", "population", "fabricated", "unit"):
    done = 0
    for tok, _line in cand:
        if done >= 5:
            break
        if len(tok) > 8:
            continue
        got = perturb(kind, tok, tex, pool)
        if not got:
            continue
        ntok, ntex, pos = got
        if ntex == tex:
            continue
        # 注入后的 N 与判定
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
        elif vn is not None and has_s(vn) and has_s(vn + step) and has_s(vn - step):
            stage = "E_disc"
        elif newnum not in ut:
            stage = "E_det"
        elif ratio >= TAU:
            stage = "E_abs"
        else:
            stage = "detected"
        results.append(dict(kind=kind, old=tok, new=ntok, stage=stage,
                            ratio=round(ratio, 4), n_untraced=len(ut)))
        print("  %-11s %-9s → %-18s %-9s ratio=%.3f ut=%-3d 标了=%s"
              % (kind, tok, ntok, stage, ratio, len(ut),
                 "否" if newnum not in ut else "是"))
        done += 1

# temporal 单独（年份）
for m in list(re.finditer(r"\b(19|20)(\d{2})\b", tex))[:6]:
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
    results.append(dict(kind="temporal", old=str(y), new=newnum, stage=stage,
                        ratio=round(ratio, 4), n_untraced=len(ut)))
    print("  %-11s %-9s → %-18s %-9s ratio=%.3f" % ("temporal", y, newnum,
                                                    stage, ratio))

print()
print("=" * 88)
print("四段归因")
print("=" * 88)
c = Counter(r["stage"] for r in results)
n = len(results)
for k in ("E_cov", "E_disc", "E_det", "E_abs", "detected"):
    if c.get(k):
        print("  %-9s %2d  (%.0f%%)" % (k, c[k], 100.0 * c[k] / n))
print()
esc = sum(v for k, v in c.items() if k.startswith("E_"))
print("  逃逸 %d/%d = %.1f%%" % (esc, n, 100.0 * esc / n if n else 0))
print()
print("  按类型：")
for kind in ("arith", "population", "fabricated", "unit", "temporal"):
    rs = [r for r in results if r["kind"] == kind]
    if not rs:
        continue
    cc = Counter(r["stage"] for r in rs)
    e = sum(v for k, v in cc.items() if k.startswith("E_"))
    print("    %-11s n=%d  逃逸=%d  %s" % (kind, len(rs), e, dict(cc)))

json.dump(dict(paper=p, pool=len(pool), inject_target=os.path.relpath(main, root),
               n_tokens=len(cand), tau=TAU, results=results,
               stages=dict(c), escape=esc, n=n),
          io.open(os.path.join(M, "out", "p3_inject_v2.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/p3_inject_v2.json")
