#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""final_check.py — 全量核对：把档案里所有可重跑脚本逐个重跑，记录退出码与关键数。

为什么要有这一步：
    这 35 轮里改过十几个数字、五次工具、两次章节结构。**每一次改动之后我都重跑过局部**，
    但没有一次是从头把所有脚本跑一遍。**绿跑只证明它跑过的那棵树**——而树改过很多次。

本脚本做的事：
    1. 按依赖顺序跑 7 个脚本
    2. 记录每个的退出码、耗时、以及落盘 json 的关键字段
    3. 输出一张总表；任何非零退出都让本脚本非零
"""
import io
import json
import os
import subprocess
import sys
import time

ARCH = r"C:\Users\21246\Desktop\model1-audit-archive"
RUN = os.path.join(ARCH, "02-方法", "可重跑")
EV = os.path.join(ARCH, "04-证据", "主结果")
PAPER = os.path.join(ARCH, "05-文档", "论文")

STEPS = [
    ("gate_samples.py",            "gate_samples.json"),
    ("outcome_family_inject.py",   "outcome_family_inject.json"),
    ("external_corpus_judge.py",   "external_corpus_judge.json"),
    ("semantic_defect_probe.py",   "semantic_defect_probe.json"),
    ("cross_manuscript_verify.py", "cross_manuscript_verify.json"),
    ("merge_paper.py",             None),
]


def key_of(name, d):
    if not isinstance(d, dict):
        return ""
    if name.startswith("gate_samples"):
        return "n_valid=%s/%s" % (d.get("n_valid"), d.get("n_samples"))
    if name.startswith("outcome_family_inject"):
        r = d.get("results") or {}
        return "J4 +%s / J5 +%s / J8 +%s" % (
            (r.get("J4") or {}).get("delta"),
            (r.get("J5") or {}).get("delta"),
            (r.get("J8") or {}).get("delta"))
    if name.startswith("external_corpus_judge"):
        return "n_papers=%s, claims=%s" % (
            d.get("n_papers"),
            ((d.get("per_check") or {}).get("claims") or {}).get("fail_rate"))
    if name.startswith("semantic_defect_probe"):
        return "n_valid=%s/%s" % (d.get("n_valid"), d.get("n_variants"))
    if name.startswith("cross_manuscript_verify"):
        return "all_match=%s" % (d.get("all_match"),)
    return ""


def main():
    rows = []
    print("%-30s %-6s %-7s %s" % ("脚本", "退出码", "耗时", "关键数"))
    print("-" * 92)
    bad = 0
    for script, json_name in STEPS:
        p = os.path.join(RUN, script)
        t0 = time.time()
        cp = subprocess.run([sys.executable, p], capture_output=True, text=True,
                            encoding="utf-8", cwd=RUN)
        sec = time.time() - t0
        note = ""
        jp = os.path.join(EV, json_name) if json_name else None
        if jp and os.path.exists(jp):
            try:
                note = key_of(json_name, json.load(io.open(jp, encoding="utf-8")))
            except Exception as e:                            # noqa: BLE001
                note = "json read err: %r" % (e,)
        elif json_name:
            note = "**json missing**"
        ok = cp.returncode == 0
        if not ok:
            bad += 1
        print("%-30s %-6d %6.1fs  %s" % (script, cp.returncode, sec, note))
        if not ok:
            print("    stderr: " + (cp.stderr or "")[-300:].replace("\n", " "))
        rows.append(dict(script=script, exit=cp.returncode, sec=round(sec, 1), note=note))

    # 断言核
    print("-" * 92)
    ca = os.path.join(PAPER, "claim_audit.py")
    t0 = time.time()
    cp = subprocess.run([sys.executable, ca], capture_output=True, text=True, encoding="utf-8")
    sec = time.time() - t0
    last = [ln for ln in (cp.stdout or "").split("\n") if "检查" in ln]
    print("%-30s %-6d %6.1fs  %s" % ("claim_audit.py", cp.returncode, sec,
                                     (last[0] if last else "")[:60]))
    if cp.returncode != 0:
        bad += 1
        print("    " + (cp.stdout or "")[-400:].replace("\n", " "))
    rows.append(dict(script="claim_audit.py", exit=cp.returncode, sec=round(sec, 1),
                     note=(last[0] if last else "")))

    print()
    print("总计 %d 个脚本，非零退出 %d 个" % (len(rows), bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
