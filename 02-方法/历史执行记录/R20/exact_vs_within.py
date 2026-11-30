#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 1 正确版：把「通过」分成「精确命中」与「容差内碰巧」

前两版都错在同一个地方：把 traced/untraced 当二分，然后猜它为什么失效。
真相是：pass 有**两种理由**——
  · exact  ：pool 里有一个 b 使 a == b（或百分比换算后相等）
  · within ：没有相等的，但有 b 落在 round(b, d) == a 的容差带内

只有 exact 才是「溯源成功」；within 是「碰巧」。

正确的负对照也换了：
  编造 A' = 相邻整数（23→24），不是 +0.5
  编造 B  = 末位 +1（小数）
"""
import io
import json
import os
import sys
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
sys.path.insert(0, M)
import verify as V                                    # noqa: E402

TEX = os.path.join(M, "out", "final", "paper.tex")
t = io.open(TEX, encoding="utf-8").read()
cand = V.extract_numbers(t)
pool = V.collect_output_numbers(
    V.load_outputs(os.path.join(M, "out", "final")))

print("N=%d  pool=%d" % (len(cand), len(pool)))
print()


def classify(a, dec):
    """→ (verdict, gap)  verdict ∈ {exact, within, none}"""
    # exact：存在 b 与 a 相等，或百分比换算后相等
    best = None
    for b in pool:
        for scale, tag in ((1.0, "same"), (100.0, "a=b*100"), (0.01, "a=b/100")):
            x = b * scale
            gap = abs(x - a)
            if best is None or gap < best[0]:
                best = (gap, tag, b)
    if best is None:
        return "none", None
    gap = best[0]
    if gap <= 1e-12:
        return "exact", gap
    # within：容差带为 10^-dec / 2
    tol = 0.5 * 10 ** (-dec) if dec >= 0 else 0.5 * 10 ** (-dec)
    if gap <= tol + 1e-12:
        return "within", gap
    return "none", gap


rows = []
for tok, _line in cand:
    try:
        a = float(tok)
    except ValueError:
        continue
    dec = V._written_decimals(tok)
    v, gap = classify(a, dec)
    cls = ("int" if dec == 0 else
           ("sci" if "e" in tok.lower() else "%ddp" % dec if dec <= 2
            else ">=3dp"))
    rows.append(dict(tok=tok, a=a, dec=dec, cls=cls, verdict=v, gap=gap))

print("=" * 78)
print("通过的理由：exact（精确命中）vs within（容差内碰巧）")
print("=" * 78)
c = Counter(r["verdict"] for r in rows)
print("  exact  : %d（%.1f%%）" % (c["exact"], 100.0 * c["exact"] / len(rows)))
print("  within : %d（%.1f%%）" % (c["within"], 100.0 * c["within"] / len(rows)))
print("  none   : %d（%.1f%%）" % (c["none"], 100.0 * c["none"] / len(rows)))
print()
print("  ⇒ 只有 exact 是「溯源成功」；within 是「碰巧落在容差带」。")
print("  ⇒ 真实溯源率 = exact / N = %d/%d = %.1f%%"
      % (c["exact"], len(rows), 100.0 * c["exact"] / len(rows)))

print()
print("=" * 78)
print("按数字形态分层")
print("=" * 78)
print("  类别     n    exact   within   none     真实溯源率")
print("  " + "-" * 62)
by = {}
for r in rows:
    by.setdefault(r["cls"], []).append(r)
for k in ("int", "1dp", "2dp", ">=3dp", "sci"):
    rs = by.get(k)
    if not rs:
        continue
    ce = sum(1 for r in rs if r["verdict"] == "exact")
    cw = sum(1 for r in rs if r["verdict"] == "within")
    cn = sum(1 for r in rs if r["verdict"] == "none")
    print("  %-7s %4d  %6d   %6d   %4d     %5.1f%%"
          % (k, len(rs), ce, cw, cn, 100.0 * ce / len(rs)))

print()
print("=" * 78)
print("within 的 gap 分布（碰巧有多巧）")
print("=" * 78)
wg = sorted(r["gap"] for r in rows if r["verdict"] == "within")
if wg:
    print("  n=%d  min=%.6g  中位=%.6g  max=%.6g"
          % (len(wg), wg[0], wg[len(wg) // 2], wg[-1]))
    q = [wg[int(x * (len(wg) - 1))] for x in (0.25, 0.5, 0.75)]
    print("  四分位：%s" % ["%.6g" % x for x in q])
    print()
    print("  ⇒ gap 越小越「像真溯源」。gap=0 就是 exact。")
    print("  ⇒ 若 within 的 gap 中位数远大于 0，说明它们确实是碰巧。")

print()
print("=" * 78)
print("修正后的负对照（编造 A' = 相邻整数）")
print("=" * 78)
fake = []
for r in rows:
    if r["dec"] == 0:
        fake.append((float(int(r["a"]) + 1), 0))
    else:
        fake.append((r["a"] + 10 ** (-r["dec"]), r["dec"]))
res = Counter()
for a, dec in fake:
    v, _g = classify(a, dec)
    res[v] += 1
print("  编造（相邻整数 / 末位+1）的判定：")
print("    exact  %d   within %d   none %d"
      % (res["exact"], res["within"], res["none"]))
print("  ⇒ 若 exact 占比很低，说明门对「改一个最小单位」是**有效**的")

json.dump(dict(n=len(rows), pool=len(pool),
               overall=dict(c),
               real_rate=round(c["exact"] / len(rows), 4),
               by_class={k: dict(n=len(v),
                                 exact=sum(1 for r in v
                                           if r["verdict"] == "exact"),
                                 within=sum(1 for r in v
                                            if r["verdict"] == "within"),
                                 none=sum(1 for r in v
                                          if r["verdict"] == "none"))
                          for k, v in by.items()},
               within_gap_median=(wg[len(wg) // 2] if wg else None),
               fake_verdicts=dict(res),
               samples=[dict(tok=r["tok"], cls=r["cls"], verdict=r["verdict"],
                             gap=r["gap"])
                        for r in sorted(rows,
                                        key=lambda z: -(z["gap"] or 0))[:15]]),
          io.open(os.path.join(M, "out", "exact_vs_within.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/exact_vs_within.json")
