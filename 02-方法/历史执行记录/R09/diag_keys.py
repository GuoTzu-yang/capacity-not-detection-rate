#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""查 data.json / data2.json 的 problems[0] 有哪些键，以及 audit/meta/context 从哪来"""
import io
import json
import os

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
D = os.path.join(M, "out", "final")

for fn in ("data.json", "data2.json"):
    p = os.path.join(D, fn)
    if not os.path.exists(p):
        print("%s 不存在" % fn)
        continue
    obj = json.load(io.open(p, encoding="utf-8"))
    print("=== %s 顶层键 ===" % fn)
    print("  %s" % list(obj.keys())[:20])
    pr = obj.get("problems")
    if isinstance(pr, list) and pr:
        print("  problems 是 list，长度 %d" % len(pr))
        print("  problems[0] 的键：%s" % sorted(pr[0].keys())[:24])
    elif isinstance(pr, dict):
        k0 = list(pr.keys())[0]
        print("  problems 是 dict，键 %s" % list(pr.keys())[:6])
        print("  problems[%r] 的键：%s" % (k0, sorted(pr[k0].keys())[:24]))
    print()

# 找 audit / meta / context 在哪个 json 里
print("=== 哪些文件含 audit / meta / context 子键 ===")
for f in sorted(os.listdir(D)):
    if not f.endswith(".json"):
        continue
    try:
        o = json.load(io.open(os.path.join(D, f), encoding="utf-8"))
    except Exception:                            # noqa: BLE001
        continue
    if isinstance(o, dict):
        hit = [k for k in ("audit", "meta", "context") if k in o]
        if hit:
            print("  %-20s 含 %s" % (f, hit))

# 找 pdf_bytes 在哪个文件
print()
print("=== pdf_bytes / pages / n_figs 出现在哪个文件 ===")
def has_key(obj, key, depth=0):
    if depth > 6:
        return False
    if isinstance(obj, dict):
        if key in obj:
            return True
        return any(has_key(v, key, depth + 1) for v in obj.values())
    if isinstance(obj, list):
        return any(has_key(v, key, depth + 1) for v in obj)
    return False

for key in ("pdf_bytes", "pages", "n_figs"):
    found = []
    for f in sorted(os.listdir(D)):
        if not f.endswith(".json"):
            continue
        try:
            o = json.load(io.open(os.path.join(D, f), encoding="utf-8"))
        except Exception:                        # noqa: BLE001
            continue
        if has_key(o, key):
            found.append(f)
    print("  %-12s → %s" % (key, found or "**无**"))
