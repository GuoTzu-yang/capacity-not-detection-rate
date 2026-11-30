#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""robustness_r6.py — R6 边界值。

核心问题：**分母为 0 时，程序静默出一个假的数，还是明确说「算不出」。**

三处真除法，保护看起来都是对的：
    outcome_family_inject  L79  ... / max(1, len(items))        ← 保护
    external_corpus_judge  L248 rate = (bad / judged) if judged else None  ← 保护
    semantic_defect_probe  L42  那是被测脚本里的表达式，不是统计除法

但「有保护」不等于「下游处理对了」。真正要测的是：
    A. fail_rate = None 时，核会怎么判？（静默通过？还是报错？）
    B. judged = 0 与 judged = 0 且 fail = 0 有区别吗？
    C. 极大 N、负数会不会溢出或产生反常值

测法：直接改产物里的值，跑核，看它响不响。
     这是「下游行为」测试，不是「上游计算」测试。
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
EV = _dir_of('evidence')
AUDIT = os.path.join(_dir_of('paper_src'), "claim_audit.py")
J = os.path.join(EV, "external_corpus_judge.json")


def run_audit():
    cp = subprocess.run([PY, AUDIT], capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=180)
    tail = "\n".join((cp.stdout or "").strip().split("\n")[-3:])
    return cp.returncode, tail


def probe(label, mutate, restore_after=True):
    orig = io.open(J, encoding="utf-8").read()
    d = json.loads(orig)
    mutate(d)
    io.open(J, "w", encoding="utf-8", newline="\n").write(
        json.dumps(d, ensure_ascii=False, indent=1))
    try:
        rc, tail = run_audit()
        print("[%s]" % label)
        print("    退出码 %d" % rc)
        failed = [l.strip() for l in tail.split("\n") if l.strip().startswith("-")]
        for l in failed[:3]:
            print("      %s" % l)
        print("    判定: %s" % ("报错（正确）" if rc != 0 else "**静默通过**"))
        return rc
    finally:
        io.open(J, "w", encoding="utf-8", newline="\n").write(orig)


def main():
    print("=" * 72)
    print("R6 边界值：分母为 0 / None / 极大 / 负数")
    print("=" * 72)
    print()

    rc0, t0 = run_audit()
    print("[基线] 退出码 %d · %s" % (rc0, t0.split("\n")[0][:80]))
    print()

    # ── A. 把一个有效判据的 fail_rate 改成 None（模拟分母为 0）
    def m1(d):
        d["per_check"]["refs"]["fail_rate"] = None
    r = probe("A refs.fail_rate = None（分母为 0 的形态）", m1)
    print()

    # ── B. judged = 0 但 fail_rate 保留旧值（自相矛盾）
    def m2(d):
        d["per_check"]["refs"]["judged"] = 0
        # fail_rate 不动，仍是 0.647 —— 0 个可判却有 64.7% 失败率
    r = probe("B refs.judged = 0 但 fail_rate 仍 0.647（矛盾）", m2)
    print()

    # ── C. fail_rate 改成负数
    def m3(d):
        d["per_check"]["refs"]["fail_rate"] = -0.5
    r = probe("C refs.fail_rate = -0.5", m3)
    print()

    # ── D. fail_rate 改成 > 1
    def m4(d):
        d["per_check"]["refs"]["fail_rate"] = 1.5
    r = probe("D refs.fail_rate = 1.5", m4)
    print()

    # ── E. 极大 N
    def m5(d):
        d["n_papers"] = 10**9
    r = probe("E n_papers = 10^9", m5)
    print()

    # ── F. 负数 N
    def m6(d):
        d["n_papers"] = -1
    r = probe("F n_papers = -1", m6)
    print()

    # 恢复确认
    rc1, _ = run_audit()
    print("[恢复后] 退出码 %d" % rc1)
    print()

    print("=" * 72)
    print("汇总：核遇到越界值时会不会静默")
    print("=" * 72)
    print("  A None       → 见上")
    print("  B judged=0   → 见上")
    print("  C 负数       → 见上")
    print("  D >1         → 见上")
    print("  E 10^9       → 见上")
    print("  F 负数 N     → 见上")


if __name__ == "__main__":
    main()
