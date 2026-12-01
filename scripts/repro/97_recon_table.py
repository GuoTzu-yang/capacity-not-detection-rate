#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""97_recon_table —— 30 篇对账表（对抗评审建议的八列，一次闭合 acap / S14 / k_need）。

列：
  paper | N | base_unt | acapA=⌊(1−τ)N⌋ | acapB=⌊N−τN⌋ | measured | 残差A | 残差B | E_null

残差 = measured − (acap + 1 − base_unt)。约定成立则残差应为 0。

关于「71 号前 k_need 条注入是否命中 36 条排除清单」：
  71 号与 41 号是**两套不同的注入**——
    41 号：五类注入（arith/population/fabricated/unit/temporal），写进 p3_30papers.records
    71 号：池外数 9000000+i 替换前 k 个 traced token，只为二分找拐点
  所以「k_need 路径与 E_null 求交」在物理上不存在交集。
  本表用「该篇 E_null 条数」作参考列，不在于求交，而在于让读者看到两套注入无关。
"""
from __future__ import annotations

import io
import json
import math
import os
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of

ARCH = _root()
TAU = 0.9

P3 = os.path.join(ARCH, "04-证据", "基准副本", "p3_30papers.json")
P1 = os.path.join(_dir_of('evidence'), "delta_hat_p1.json")
PN = os.path.join(_dir_of('evidence'), "recalc_with_null.json")
PQA = os.path.join(ARCH, "04-证据", "基准副本", "qwen_answers.json")

p3 = json.load(io.open(P3, encoding="utf-8"))
p1 = json.load(io.open(P1, encoding="utf-8"))
pn = json.load(io.open(PN, encoding="utf-8"))
qa = json.load(io.open(PQA, encoding="utf-8"))

info = p3["paper_info"]
nul = {}
for r in pn["per_record"]:
    if r["s14_null"]:
        nul[r["paper"]] = nul.get(r["paper"], 0) + 1

archived = {x["paper"]: x["acap"] for x in qa.get("pilot", [])}

rows = []
for r in p1["rows"]:
    p = r["paper"]
    N = r["N"]
    bu = r["base_unt"]
    aA = math.floor((1 - TAU) * N)
    aB = math.floor(N - TAU * N)
    predA = aA + 1 - bu
    predB = aB + 1 - bu
    m = r.get("measured")
    rows.append(dict(
        paper=p, N=N, base_unt=bu,
        acap_archived=archived.get(p),
        acapA=aA, acapB=aB,
        predA=predA, predB=predB,
        measured=m,
        residA=(m - predA) if m is not None else None,
        residB=(m - predB) if m is not None else None,
        e_null=nul.get(p, 0),
        base_ratio=info[p]["base_ratio"],
        status=r["status"],
    ))

hdr = ("| 篇 | N | base_unt | 存档acap | ⌊(1−τ)N⌋ | ⌊N−τN⌋ | 71号拐点 | 残差A | 残差B | E_null |")
sep = "|---|---|---|---|---|---|---|---|---|---|"
print(hdr)
print(sep)
for x in rows:
    f = lambda v: "—" if v is None else str(v)
    print("| %s | %d | %d | %s | %d | %d | %s | %s | %s | %d |"
          % (x["paper"], x["N"], x["base_unt"], f(x["acap_archived"]),
             x["acapA"], x["acapB"], f(x["measured"]),
             ("%+d" % x["residA"]) if x["residA"] is not None else "—",
             ("%+d" % x["residB"]) if x["residB"] is not None else "—",
             x["e_null"]))

print()
ok = [x for x in rows if x["measured"] is not None]
diff_acap = [x for x in rows if x["acapA"] != x["acapB"]]
print("汇总：")
print("  可对账 %d / %d 篇" % (len(ok), len(rows)))
print("  两种 acap 写法不同号的篇数 = %d  %s"
      % (len(diff_acap), [x["paper"][-8:] for x in diff_acap]))
print("  残差A==0 的篇数 = %d / %d" % (sum(1 for x in ok if x["residA"] == 0), len(ok)))
print("  残差B==0 的篇数 = %d / %d" % (sum(1 for x in ok if x["residB"] == 0), len(ok)))
print("  存档 acap 覆盖 %d 篇（qwen_answers 只有 pilot）" % len(archived))
for x in ok:
    if x["residB"] != 0:
        print("  残差B≠0：%s  residB=%+d  (base_ratio=%.6f, status=%s)"
              % (x["paper"], x["residB"], x["base_ratio"], x["status"]))
print()
print("  E_null 非零的篇：%s" % {x["paper"]: x["e_null"] for x in rows if x["e_null"]})
print("  min=1 那篇的 E_null = %d（若为 0，则对抗评审的 K6 疑虑不成立）"
      % next((x["e_null"] for x in rows if x["measured"] == 1), -1))

out = os.path.join(_dir_of('evidence'), "recon_table.json")
json.dump(dict(tau=TAU, rows=rows,
               notes="71号与41号是两套注入；E_null 列仅作对照，不求交"),
          io.open(out, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print()
print("已写", out)
