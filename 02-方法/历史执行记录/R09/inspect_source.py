#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""看冻结表顶层的 source / generated_from / y / x / n"""
import io
import json
import os

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
D = os.path.join(M, "out", "final")
fz = json.load(io.open(os.path.join(D, "冻结数字.json"), encoding="utf-8"))

for k in ("source", "generated_from", "y", "x", "n"):
    print("%-16s = %r" % (k, fz.get(k)))
print()

# 若 source 是路径，看它存在吗
src = fz.get("source")
if isinstance(src, str):
    for cand in (src, os.path.join(D, src), os.path.join(M, src)):
        print("  %-50s %s" % (cand[:50], "存在" if os.path.exists(cand) else "不存在"))

# 若 generated_from 是路径，看它存在吗
gf = fz.get("generated_from")
if isinstance(gf, str):
    for cand in (gf, os.path.join(D, gf), os.path.join(M, gf)):
        print("  %-50s %s" % (cand[:50], "存在" if os.path.exists(cand) else "不存在"))

# source 若是文件，看它是不是可以解析 path 的 JSON
print()
print("=== 若 source 指向一个 JSON，能否用 path (data.n_commands) 取到值 ===")
target = None
for cand in ([src] if isinstance(src, str) else []):
    for p in (cand, os.path.join(D, cand), os.path.join(M, cand)):
        if os.path.exists(p):
            target = p
            break
if target:
    print("  基准文件：%s（%d B）" % (target, os.path.getsize(target)))
    try:
        obj = json.load(io.open(target, encoding="utf-8"))
        print("  顶层键：%s" % list(obj.keys())[:12])
        # 试取 data.n_commands
        cur = obj
        ok = True
        for seg in "data.n_commands".split("."):
            if isinstance(cur, dict) and seg in cur:
                cur = cur[seg]
            else:
                ok = False
                break
        print("  用 path 'data.n_commands' 取值：%s" % (repr(cur) if ok else "**取不到**"))
    except Exception as e:                       # noqa: BLE001
        print("  解析失败：%s" % str(e)[:80])
else:
    print("  **没有可作为基准的文件**")
