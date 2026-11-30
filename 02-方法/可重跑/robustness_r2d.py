#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""robustness_r2d.py — R2 第四轮：P1 三个脚本的输入缺失行为。

对抗评审的优先级：
    P0 产出论文核心数字的脚本 → 已测 external_corpus_judge
    P1 被其他脚本调用的中间产物生成脚本
    P2 只做格式化/排版的

这一轮测 P1 里的三个：
    gate_samples.py          无外部输入（纯构造），只测「产物有没有质量判据」
    outcome_family_inject.py 读 PROJ/out/kzs2026/A/冻结数字-带kind.json
    semantic_defect_probe.py 读项目文件 + 跑子进程
    cross_manuscript_verify.py 读 PROJ/out/kzs2026/<p>/paper.tex + 跑 PROJ/verify.py

手法：把输入临时改名 → 跑 → 立刻改回。绝不修改内容。
      与之前测 claim_audit.py 完全同一套。
风险控制：每个 case 用 try/finally，即使脚本崩溃也一定恢复。
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import json
import os
import shutil
import subprocess
import sys

PY = sys.executable
ARCH = _root()
PROJ = os.environ.get("AUDITEE_ROOT", r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch")
BIN = _dir_of('scripts')
EV = _dir_of('evidence')


def run(script, timeout=300):
    cp = subprocess.run([PY, os.path.join(BIN, script)], capture_output=True,
                        text=True, encoding="utf-8", errors="replace", timeout=timeout)
    tail = ((cp.stdout or "") + (cp.stderr or "")).strip().split("\n")[-2:]
    return cp.returncode, " | ".join(t.strip()[:100] for t in tail if t.strip())


def probe(label, script, victim_path, out_json):
    """移走 victim_path，跑 script，判定，恢复。"""
    if not os.path.exists(victim_path):
        print("[%s] 输入不存在，跳过：%s" % (label, victim_path))
        return None
    bak = victim_path + ".r2dbak"
    had_out = os.path.exists(out_json)
    if had_out:
        shutil.copy(out_json, out_json + ".r2dbak")
    shutil.move(victim_path, bak)
    try:
        rc, tail = run(script)
        verdict = "报错退出" if rc != 0 else "**静默通过**"
        print("[%s]" % label)
        print("    移走: %s" % os.path.basename(victim_path))
        print("    退出码 %d · %s" % (rc, tail))
        print("    判定: %s" % verdict)
        return (label, rc, verdict)
    finally:
        shutil.move(bak, victim_path)
        if had_out:
            shutil.move(out_json + ".r2dbak", out_json)


def check_verdict_field(label, out_json):
    """产物里有没有可机读的质量判据。"""
    if not os.path.exists(out_json):
        print("[%s] 产物不存在" % label)
        return None
    d = json.load(io.open(out_json, encoding="utf-8"))
    keys = list(d.keys()) if isinstance(d, dict) else []
    has = [k for k in keys if "verdict" in k.lower() or "status" in k.lower()
           or "ok" in k.lower() or "degrad" in k.lower()]
    print("[%s] 产物顶层键: %s" % (label, keys[:6]))
    print("    可机读质量判据: %s" % ("有 " + str(has) if has else "**没有**"))
    return ("质量判据", 0, "有" if has else "**没有**")


def main():
    print("=" * 72)
    print("R2-D：P1 三个脚本的输入缺失 + 质量判据")
    print("=" * 72)
    print()

    results = []

    # 基线
    for s in ("gate_samples.py", "outcome_family_inject.py",
              "semantic_defect_probe.py", "cross_manuscript_verify.py"):
        rc, tail = run(s)
        print("[基线] %-28s 退出码 %-2d %s" % (s, rc, tail[:80]))
    print()

    # ── ① outcome_family_inject：移走 FROZEN
    r = probe("① outcome_family_inject · 冻结数字缺失",
              "outcome_family_inject.py",
              os.path.join(PROJ, "out", "kzs2026", "A", "冻结数字-带kind.json"),
              os.path.join(EV, "outcome_family_inject.json"))
    if r:
        results.append(r)
    print()

    # ── ② cross_manuscript_verify：移走一篇的 paper.tex
    vict = None
    for p in sorted(os.listdir(os.path.join(PROJ, "out", "kzs2026"))):
        t = os.path.join(PROJ, "out", "kzs2026", p, "paper.tex")
        if os.path.exists(t):
            vict = t
            break
    if vict:
        r = probe("② cross_manuscript_verify · 一篇 paper.tex 缺失",
                  "cross_manuscript_verify.py", vict,
                  os.path.join(EV, "cross_manuscript_verify.json"))
        if r:
            results.append(r)
    print()

    # ── ③ 质量判据：看每个产物有没有可机读字段
    for s, j in (("gate_samples.py", "gate_samples.json"),
                 ("outcome_family_inject.py", "outcome_family_inject.json"),
                 ("semantic_defect_probe.py", "semantic_defect_probe.json"),
                 ("cross_manuscript_verify.py", "cross_manuscript_verify.json")):
        r = check_verdict_field(s.replace(".py", ""), os.path.join(EV, j))
        if r:
            results.append(r)
        print()

    # 恢复后确认
    print("[恢复后基线]")
    for s in ("gate_samples.py", "outcome_family_inject.py",
              "semantic_defect_probe.py", "cross_manuscript_verify.py"):
        rc, tail = run(s)
        print("    %-28s 退出码 %-2d" % (s, rc))
    print()

    print("=" * 72)
    print("汇总")
    print("=" * 72)
    for nm, rc, v in results:
        print("  %-42s %s" % (nm[:42], v))
    silent = [r for r in results if "静默" in r[2]]
    print()
    print("静默项: %d" % len(silent))
    missing = [r for r in results if r[2] == "**没有**"]
    print("缺可机读质量判据的产物: %d / 4" % len(missing))


if __name__ == "__main__":
    main()
