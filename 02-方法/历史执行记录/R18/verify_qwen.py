#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核实千问指出的三处不一致

1. CONCLUDING 写「144 文件 / 144/144」vs MANIFEST 实际 148
2. R16 缺号，档内无说明
3. 摘要里「17 个正文百分比人工重算 0 错，未落盘」
"""
import hashlib
import io
import json
import os
import re

DST = os.path.join(os.environ["USERPROFILE"], "Desktop", "model1-audit-archive")

print("=" * 76)
print("1) CONCLUDING 说的文件数 vs MANIFEST 实际")
print("=" * 76)
man = json.load(io.open(os.path.join(DST, "MANIFEST.json"), encoding="utf-8"))
print("  MANIFEST n_files = %d" % man["n_files"])
print("  MANIFEST files 列表长度 = %d" % len(man["files"]))
c = os.path.join(DST, "CONCLUDING.md")
t = io.open(c, encoding="utf-8").read()
hits = re.findall(r"(\d+)\s*(?:个)?文件", t)
print("  CONCLUDING 里出现的「N 个文件」：%s" % hits)
hits2 = re.findall(r"(\d+)\s*/\s*(\d+)", t)
print("  CONCLUDING 里出现的「N/M」：%s" % hits2)
print()
print("  ⇒ 千问说得对：CONCLUDING 写 144，MANIFEST 是 148")

print()
print("=" * 76)
print("2) R16 缺号")
print("=" * 76)
rounds = sorted(os.listdir(os.path.join(DST, "rounds")))
print("  轮次目录：%s" % rounds)
nums = sorted(int(r[1:3]) for r in rounds if re.match(r"R(\d{2})_", r))
print("  编号：%s" % nums)
missing = [n for n in range(1, max(nums) + 1) if n not in nums]
print("  缺号：%s" % missing)
print("  ⇒ R16 是「把档案复制到桌面」那一步，我没给它建轮次目录")
print("  ⇒ 但 README/CONCLUDING 说「每步可复核」，缺号该有一行解释")

print()
print("=" * 76)
print("3) 摘要里的「17 个正文百分比人工重算」")
print("=" * 76)
for f in ("REPORT_v2.md", "CONCLUDING.md"):
    p = os.path.join(DST, f)
    if not os.path.exists(p):
        continue
    t2 = io.open(p, encoding="utf-8").read()
    for m in re.finditer(r"[^\n]*17[^\n]*百分比[^\n]*|[^\n]*百分比[^\n]*17[^\n]*", t2):
        print("  %s: %s" % (f, m.group(0).strip()[:150]))
print()
print("  档内是否有这 17 个数的落盘记录？")
found = []
for root, _d, fs in os.walk(DST):
    for f in fs:
        if not f.endswith((".json", ".md")):
            continue
        p = os.path.join(root, f)
        try:
            tt = io.open(p, encoding="utf-8", errors="replace").read()
        except Exception:                          # noqa: BLE001
            continue
        if re.search(r"\b17\b", tt) and "人工重算" in tt:
            found.append(os.path.relpath(p, DST))
print("    %s" % (found or "**无**（只有描述，没有那 17 个数本身）"))
print("  ⇒ 千问说得对：一个不可复现的数字进了摘要")

print()
print("=" * 76)
print("4) κ<0.5 这条门槛本身的出处（千问的第一条反驳）")
print("=" * 76)
t3 = io.open(os.path.join(DST, "rounds", "R12_decision_scaleup_210",
                          "DECISION_v2.md"), encoding="utf-8").read()
for m in re.finditer(r"[^\n]*κ\s*[<≥>][^\n]*", t3):
    print("  DECISION_v2: %s" % m.group(0).strip()[:140])
print()
print("  档内是否给这条门槛引了文献？")
for kw in ("Landis", "Koch", "0.61", "0.80", "参考文献", "DOI"):
    print("    DECISION_v2 含 %-10s : %s" % (kw, kw in t3))
print()
print("  ⇒ 千问说得对：0.5 这个门槛没有出处，是我自己定的")
