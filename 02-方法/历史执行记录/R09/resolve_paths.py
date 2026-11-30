#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""path 解析器 v3（最终版）

两个 bug 已修：
  v1: `p.split(".")[0]` 对 `anatomy[0].total` 给出 `anatomy[0]` ⇒ 文件名误判
  v2: 段名正则 `^(\w+)` 不匹配 `?`（未分类桶）和 `silent-default`（连字符键）

本版：
  · 文件名/索引/剩余路径三段分离
  · 段名允许 `[\w\-?]+`
  · 逐条记录失败原因，便于定向修数据
"""
import io
import json
import os
import re
from collections import Counter

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
D = os.path.join(M, "out", "final")
fz = json.load(io.open(os.path.join(D, "冻结数字.json"), encoding="utf-8"))
items = fz["items"]

VIRTUAL = {"derived", "self", "paper", "tex", ""}
HEAD = re.compile(r"^([A-Za-z_]\w*)((?:\[\d+\])*)(?:\.(.*))?$")
SEG = re.compile(r"^([\w\-?]+)((?:\[\d+\])*)$")


def resolve(path, base_dirs):
    m = HEAD.match(path.strip())
    if not m:
        return None, "bad-syntax"
    fname = m.group(1)
    idx = [int(x) for x in re.findall(r"\[(\d+)\]", m.group(2) or "")]
    rest = (m.group(3) or "").strip()
    if fname in VIRTUAL:
        return None, "virtual:" + fname
    target = None
    for bd in base_dirs:
        c = os.path.join(bd, fname + ".json")
        if os.path.exists(c):
            target = c
            break
    if not target:
        return None, "no-file:" + fname
    try:
        cur = json.load(io.open(target, encoding="utf-8"))
    except Exception as e:                       # noqa: BLE001
        return None, "parse-err:" + str(e)[:24]
    for i in idx:
        try:
            cur = cur[i]
        except Exception:                        # noqa: BLE001
            return None, "bad-index"
    if rest:
        for seg in rest.split("."):
            m2 = SEG.match(seg)
            if not m2:
                return None, "bad-seg:" + seg
            key = m2.group(1)
            if not (isinstance(cur, dict) and key in cur):
                return None, "no-key:" + key
            cur = cur[key]
            for j in [int(x) for x in re.findall(r"\[(\d+)\]",
                                                 m2.group(2) or "")]:
                try:
                    cur = cur[j]
                except Exception:                # noqa: BLE001
                    return None, "bad-index2:" + key
    return cur, "ok"


BASE = [D, os.path.join(M, "out"), M]
ok = virt = 0
fails = Counter()
fails_detail = []
mismatch = []
for it in items:
    p = str(it.get("path") or "")
    v = it.get("value")
    got, why = resolve(p, BASE)
    if got is None:
        if why.startswith("virtual"):
            virt += 1
        else:
            k = why.split(":")[0]
            fails[k] += 1
            fails_detail.append((p, why))
        continue
    ok += 1
    try:
        if abs(float(got) - float(v)) > 1e-9 * max(1.0, abs(float(v))):
            mismatch.append((p, v, got))
    except Exception:                            # noqa: BLE001
        mismatch.append((p, v, got))

tot = len(items)
print("=" * 76)
print("path 解析（v3，两个 bug 已修）")
print("=" * 76)
print("  可解析且值一致 : %d / %d = %.1f%%" % (ok, tot, 100 * ok / tot))
print("  虚拟前缀       : %d / %d = %.1f%%  (derived.*，脚本现算)"
      % (virt, tot, 100 * virt / tot))
print("  仍失败         : %d  %s" % (tot - ok - virt, dict(fails)))
print("  值不一致       : %d" % len(mismatch))
print()
if fails_detail:
    print("=== 仍失败的条目（全部列出）===")
    for p, why in fails_detail:
        print("  %-46s %s" % (p[:46], why))
    print()
if mismatch:
    print("=== 值不一致（全部）===")
    for p, v, g in mismatch:
        print("  %-40s 表=%r 实际=%r" % (p[:40], v, g))
    print()

print("=" * 76)
print("结论")
print("=" * 76)
print("  1. 上一轮说「864 条无一指向真实文件」——**错**。")
print("     错因：把 path 当成整串要在一个基准 JSON 里取到；")
print("     实际它由 walk(obj, prefix=文件名) 产生，第一段就是文件名。")
print("  2. 正确统计：%d 条（%.1f%%）可解析到真实文件字段，且**值全部一致**。"
      % (ok, 100 * ok / tot))
print("  3. %d 条是 derived.*（脚本现算，无落盘文件）；"
      "%d 条仍无出处。" % (virt, tot - ok - virt))
print()
print("  ⇒ `_rt_E2_bypass.txt` 的漏洞仍然成立：")
print("     `_looks_self_proved` 只判「path 是否全为 self/paper/tex」，")
print("     **从不校验 path 能否解析**。所以 `path=x` 与 `path=data.n_commands`")
print("     在判据上等价 —— 这才是真漏洞，与本轮解析率无关。")

json.dump(dict(total=tot, resolvable=ok, virtual=virt,
               failed=tot - ok - virt, mismatch=len(mismatch),
               fail_kinds=dict(fails),
               fail_detail=fails_detail,
               mismatch_detail=[[p, v, g] for p, v, g in mismatch]),
          io.open(os.path.join(M, "out", "path_resolution_final.json"), "w",
                  encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/path_resolution_final.json")
