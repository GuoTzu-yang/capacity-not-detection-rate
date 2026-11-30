#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 exit code 重判受控实验的 5 类注入

上一轮用 items[0].status 判检出，那是误读（json 是纯 list，无 overall 字段）。
正确判据是 exit code：rc=2 表示存在 not_found。
"""
import io
import json
import os
import re
import subprocess
import sys

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
OUT = os.path.join(M, "out", "controlled2")
os.makedirs(OUT, exist_ok=True)
SRC = os.path.join(M, "out", "controlled", "source_min.txt")
PY = sys.executable

BASE = ("Fixing that and registering what the generator prints leaves 5690 "
        "tokens with 143 untraced (2.51 %), of which 23 (16.1 %) are "
        "computed values with no source.")

V = {
    "C0_base": BASE,
    "M1_arithmetic": BASE.replace("2.51 %", "4.50 %"),
    "M2_unit": BASE.replace("143 untraced", "143 untraced occurrences"),
    "M3_population": BASE + " The same 97.5 % agreement holds on these 143.",
    "M4_stale": BASE + " The dangerous direction occurs 0 times in 138 cases.",
    "M5_fabricated": BASE + " A further 8317 tokens were untraced.",
    "C1_absent": BASE.replace("143 untraced", "1430 untraced"),
}

print("=" * 78)
print("用 exit code 重判（rc=2 ⇒ 存在 not_found）")
print("=" * 78)
rows = []
for tag, sent in V.items():
    dp = os.path.join(OUT, "d_%s.txt" % tag)
    js = os.path.join(OUT, "v_%s.json" % tag)
    io.open(dp, "w", encoding="utf-8", newline="\n").write(sent + "\n")
    r = subprocess.run(
        [PY, "-m", "report_workflow", "check-draft", dp, "--source", SRC,
         "--json", js],
        cwd=M, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=900,
        env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    out = (r.stdout or "") + (r.stderr or "")
    n_nf = len(re.findall(r"NOT_FOUND", out))
    # 句级明细
    per = []
    if os.path.exists(js):
        d = json.load(io.open(js, encoding="utf-8"))
        items = d if isinstance(d, list) else (d.get("sentences") or [])
        for it in items:
            per.append((it.get("status"),
                        sum(1 for f in (it.get("items") or [])
                            if f.get("status") != "found")))
    rows.append(dict(tag=tag, rc=r.returncode, n_notfound=n_nf, per=per))
    print("%-16s rc=%-2d NOT_FOUND行=%d  句级=%s"
          % (tag, r.returncode, n_nf, per))

print()
print("=" * 78)
print("判定（rc != 0 即视为检出）")
print("=" * 78)
base = next(x for x in rows if x["tag"] == "C0_base")
print("基线 rc=%d（应为 0）%s" % (base["rc"],
                                 "" if base["rc"] == 0 else " ⚠ 基线非零"))
det, miss = [], []
for x in rows:
    if not x["tag"].startswith("M"):
        continue
    (det if x["rc"] != 0 else miss).append(x["tag"])
print("  检出：%s" % (det or "无"))
print("  漏检：%s" % (miss or "无"))
print("  ⇒ 检出率 %d/5" % len(det))
neg = next(x for x in rows if x["tag"] == "C1_absent")
print("  负对照 C1: rc=%d %s" % (neg["rc"],
                                 "检出 ✔" if neg["rc"] != 0 else "**未检出**"))

json.dump(rows, io.open(os.path.join(M, "out", "controlled2-test.json"), "w",
                        encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/controlled2-test.json")
