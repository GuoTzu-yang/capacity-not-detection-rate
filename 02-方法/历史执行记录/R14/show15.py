#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""输出 B 判 L3 而 A 不判的全部 15 条，供第三人裁定"""
import io
import json
import os

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
S = json.load(io.open(os.path.join(M, "out", "base_rate_sample_v5.json"),
                      encoding="utf-8"))
sent = {s["i"]: s["sentence"] for s in S}


def load(p):
    g = {}
    for ln in io.open(p, encoding="utf-8", errors="replace"):
        ln = ln.strip()
        if ln.startswith("{"):
            try:
                o = json.loads(ln)
            except Exception:                      # noqa: BLE001
                continue
            if isinstance(o.get("i"), int):
                g[o["i"]] = (str(o.get("label") or "").upper(),
                             str(o.get("why") or "")[:110])
    return g


A = load(os.path.join(M, "out", "coderA_212.jsonl"))
B = load(os.path.join(M, "out", "coderB_212.jsonl"))

rows = [(i, A[i][0], B[i][1], A[i][1]) for i in sorted(set(A) & set(B))
        if B[i][0] == "L3" and A[i][0] != "L3"]

print("=== B 判 L3、A 不判：%d 条 ===" % len(rows))
for k, (i, alab, bw, aw) in enumerate(rows, 1):
    print()
    print("[%02d] i=%03d  A=%s" % (k, i, alab))
    print("     句：%s" % sent[i])
    print("     B：%s" % bw)
    print("     A：%s" % aw)
