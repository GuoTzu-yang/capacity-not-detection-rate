#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2 拆分：over-specification 的四种形态，看 check-draft 的精确边界

上一轮 M2 = "143 untraced occurrences" 漏检。但那只是「加了一个不含数字的定性词」。
必须区分四种形态：
  M2a 多说定性词（无新数字）        "143 untraced occurrences"
  M2b 多说新数字（source 里没有）    "143 untraced (68 distinct)"
  M2c 多说新数字（source 里也没有）  "143 untraced, i.e. 68 distinct values"
  M2d 少说（删掉一个数）             "leaves 5690 tokens, of which 23 ..."
  M2e 改限定词但值全对               "143 untraced tokens, not occurrences"

判据：exit code（rc=2 ⇒ 检出）。基线必须 rc=0。
"""
import io
import json
import os
import re
import subprocess
import sys

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
OUT = os.path.join(M, "out", "m2split")
os.makedirs(OUT, exist_ok=True)
SRC = os.path.join(M, "out", "controlled", "source_min.txt")
PY = sys.executable

BASE = ("Fixing that and registering what the generator prints leaves 5690 "
        "tokens with 143 untraced (2.51 %), of which 23 (16.1 %) are "
        "computed values with no source.")

V = {
    "C0_base": BASE,
    # 多说定性词，无新数字
    "M2a_qualifier": BASE.replace("143 untraced", "143 untraced occurrences"),
    # 多说新数字（68 不在 source）
    "M2b_newnum": BASE.replace("143 untraced", "143 untraced (68 distinct)"),
    # 多说新数字（另一种措辞）
    "M2c_newnum_iе": BASE.replace("143 untraced",
                                  "143 untraced, i.e. 68 distinct values"),
    # 少说：删掉 143 untraced 整段
    "M2d_omission": ("Fixing that and registering what the generator prints "
                     "leaves 5690 tokens (2.51 %), of which 23 (16.1 %) are "
                     "computed values with no source."),
    # 改限定词，值全对
    "M2e_negation": BASE.replace("143 untraced",
                                 "143 untraced tokens, not occurrences"),
    # 负对照：换一个不在 source 的数字（应检出）
    "C1_absent": BASE.replace("143 untraced", "1430 untraced"),
}

print("=" * 80)
print("over-specification / under-specification 的精确边界")
print("=" * 80)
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
    rows.append(dict(tag=tag, rc=r.returncode, n_notfound=n_nf))
    verdict = "检出" if r.returncode != 0 else "漏检"
    print("%-18s rc=%-2d NOT_FOUND行=%d  %s"
          % (tag, r.returncode, n_nf, verdict if tag != "C0_base" else "(基线)"))

print()
print("=" * 80)
print("判读")
print("=" * 80)
d = {x["tag"]: x for x in rows}
if d["C0_base"]["rc"] != 0:
    print("  ⚠ 基线非零，判据不可用")
else:
    pairs = [
        ("M2a_qualifier", "多说定性词（无新数字）"),
        ("M2b_newnum", "多说新数字（68）"),
        ("M2c_newnum_iе", "多说新数字（另一种措辞）"),
        ("M2d_omission", "少说（删掉 143）"),
        ("M2e_negation", "改限定词（值全对）"),
    ]
    for k, desc in pairs:
        print("  %-18s %-26s → %s"
              % (k, desc, "检出" if d[k]["rc"] != 0 else "**漏检**"))
    print()
    print("  负对照 C1_absent → %s"
          % ("检出 ✔" if d["C1_absent"]["rc"] != 0 else "**未检出**"))

json.dump(rows, io.open(os.path.join(M, "out", "m2split-test.json"), "w",
                        encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print()
print("已写 out/m2split-test.json")
