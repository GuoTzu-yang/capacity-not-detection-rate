#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段①：把全部 D_computed token 捞出来，附上下文与所属产物

判据：D_computed 按定义是「coefficients, RMSE, percentages —— the only class
that must have a source」。要判断「真错」还是「只是没标来源」，需要：
  token 原值 / 上下文 / 该题的产物文件 / 能否在某处找到同值
"""
import io
import json
import os
import sys

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
sys.path.insert(0, M)
os.chdir(M)

import untraced as U
import verify as V

cfg = json.load(io.open(os.path.join(M, "runs.json"), encoding="utf-8"))
rows = []

for name, it in cfg.items():
    d = os.path.join(M, it["out"])
    if not os.path.exists(os.path.join(d, "paper.tex")):
        continue
    text = io.open(os.path.join(d, "paper.tex"), encoding="utf-8").read()
    outs = V.load_outputs(d)
    r = V.trace(text, outs)
    unt = r.get("untraced") or []
    dv = U.data_values_of(U.find_data_file(d))
    for u in unt:
        k = U.classify_token(u["token"], dv)
        if k == "D_computed":
            rows.append(dict(
                problem=name,
                dir=it["out"],
                token=u["token"],
                context=(u.get("context") or "").replace("\n", " ")[:120],
                has_data=bool(dv),
                n_products=len(outs) if hasattr(outs, "__len__") else -1,
            ))

print("D_computed 总数：%d" % len(rows))
print()

# 按题目分组
from collections import Counter
by = Counter(x["problem"] for x in rows)
print("=== 按题目分布 ===")
for k, v in by.most_common():
    print("  %-16s %d" % (k, v))
print()

print("=== 逐个 token ===")
for i, x in enumerate(rows, 1):
    print("[%2d] %-14s token=%-10s" % (i, x["problem"], x["token"]))
    print("     上下文：%s" % x["context"][:110])

# 落盘，供下一步逐个核值
outp = os.path.join(M, "out", "d_computed_audit.json")
json.dump(rows, io.open(outp, "w", encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 %s" % outp)
