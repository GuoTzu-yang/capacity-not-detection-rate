#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核实 check-draft 的「整体判定」到底是什么

上一轮我把 items[0].status 当 overall —— 但 json 是纯 list，没有 overall 字段。
真正的整体判定只可能在两处：
  (a) exit code
  (b) stdout 的最后一行 / 汇总行

本脚本对 8 个 case 同时记录 exit code 与 stdout，看整体判定是否与「任一 not_found」一致。
"""
import io
import json
import os
import re
import subprocess
import sys

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
OUT = os.path.join(M, "out", "controlled")
SRC = os.path.join(OUT, "source_min.txt")
PY = sys.executable

GOOD = "We found 143 untraced values."
BAD = "A further 8317 tokens were untraced."

CASES = [
    ("1g",     [GOOD]),
    ("1b",     [BAD]),
    ("2_gb",   [GOOD, BAD]),
    ("2_bg",   [BAD, GOOD]),
    ("3_gbb",  [GOOD, BAD, BAD]),
    ("3_bbb",  [BAD, BAD, BAD]),
    ("4_gbbb", [GOOD, BAD, BAD, BAD]),
]

print("=" * 80)
print("check-draft 的整体判定：exit code + stdout 汇总")
print("=" * 80)
rows = []
for tag, sents in CASES:
    dp = os.path.join(OUT, "xc_%s.txt" % tag)
    js = os.path.join(OUT, "xc_%s.json" % tag)
    io.open(dp, "w", encoding="utf-8", newline="\n").write(
        " ".join(sents) + "\n")
    r = subprocess.run(
        [PY, "-m", "report_workflow", "check-draft", dp, "--source", SRC,
         "--json", js],
        cwd=M, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=900,
        env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    out = (r.stdout or "") + (r.stderr or "")
    n_found = len(re.findall(r"FOUND", out)) - len(re.findall(r"NOT_FOUND", out))
    n_nf = len(re.findall(r"NOT_FOUND", out))
    # 最后一行非空
    lines = [l for l in out.split("\n") if l.strip()]
    last = lines[-1][:90] if lines else ""
    rows.append(dict(case=tag, rc=r.returncode, n_notfound=n_nf, last=last,
                     n_sent=len(sents)))
    print("%-8s rc=%-2d  NOT_FOUND 行=%d  末行=%r"
          % (tag, r.returncode, n_nf, last))

print()
print("=" * 80)
print("判读")
print("=" * 80)
print("  含错数的用例：6 个（1b/2_gb/2_bg/3_gbb/3_bbb/4_gbbb）")
nf_cases = [x for x in rows if x["n_notfound"] > 0]
rc_nonzero = [x for x in rows if x["rc"] != 0]
print("  NOT_FOUND 行 > 0 的：%d 个 %s" % (len(nf_cases), [x["case"] for x in nf_cases]))
print("  exit code != 0 的：%d 个 %s" % (len(rc_nonzero), [x["case"] for x in rc_nonzero]))
print()
if len(rc_nonzero) == len(nf_cases):
    print("  ⇒ exit code 与「存在 not_found」一致：整体判定由 exit code 承担，**正确**")
    print("  ⇒ 我上一轮把 items[0].status 当 overall 是**误读**，'聚合 bug'不成立")
elif not rc_nonzero:
    print("  ⇒ exit code 恒为 0：**工具没有整体判定**，调用方必须自己聚合句级结果")
    print("  ⇒ 这是一个真实的可用性缺陷（但不叫聚合 bug）")
else:
    print("  ⇒ exit code 与 not_found 部分对应，需逐例看")

json.dump(rows, io.open(os.path.join(M, "out", "exitcode-test.json"), "w",
                        encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/exitcode-test.json")
