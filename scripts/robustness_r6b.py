#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""robustness_r6b.py — R6 补测：空集 与 单元素。

为什么补：
    objective 给 R6 列的边界是「空集、单元素、极大 N、分母为 0、负数」。
    robustness_r6.py 测了后三个（10^9 / -1 / None）和两个越界（-0.5 / 1.5），
    **但没测空集和单元素** —— 那正是「数组长度退化到 0 或 1」的形态，
    而 Python 里 `sum(x)/len(x)` 在 len=0 时炸、在 len=1 时恒等于那个元素，
    两种都是经典静默。

测法：直接改产物里的 per_paper 数组，看核的反应。
    A. per_paper = []            空集
    B. per_paper = [1 条]        单元素
    C. per_check 全清空          空字典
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
    out = (cp.stdout or "") + (cp.stderr or "")
    fails = [l.strip() for l in out.split("\n") if l.strip().startswith("- [")]
    return cp.returncode, fails


def probe(label, mutate):
    orig = io.open(J, encoding="utf-8").read()
    d = json.loads(orig)
    try:
        mutate(d)
    except Exception as e:
        print("[%s] 构造失败: %s" % (label, e))
        return None
    io.open(J, "w", encoding="utf-8", newline="\n").write(
        json.dumps(d, ensure_ascii=False, indent=1))
    try:
        rc, fails = run_audit()
        verdict = "报错退出" if rc != 0 else "**静默通过**"
        print("[%s]" % label)
        print("    退出码 %d · 失败项 %d 条" % (rc, len(fails)))
        for l in fails[:3]:
            print("      %s" % l[:100])
        print("    判定: %s" % verdict)
        return (label, rc, verdict)
    finally:
        io.open(J, "w", encoding="utf-8", newline="\n").write(orig)


def main():
    print("=" * 72)
    print("R6 补测：空集 / 单元素 / 空字典")
    print("=" * 72)
    print()

    orig = io.open(J, encoding="utf-8").read()
    d0 = json.loads(orig)
    print("[基线] per_paper %d 条 · per_check %d 项 · 退出码见下" %
          (len(d0["per_paper"]), len(d0["per_check"])))
    rc0, _ = run_audit()
    print("    退出码 %d" % rc0)
    print()

    results = []

    # ── A. 空集
    def m1(d):
        d["per_paper"] = []
    r = probe("A per_paper = []（空集）", m1)
    if r:
        results.append(r)
    print()

    # ── B. 单元素
    def m2(d):
        d["per_paper"] = d["per_paper"][:1]
    r = probe("B per_paper 只留 1 条（单元素）", m2)
    if r:
        results.append(r)
    print()

    # ── C. per_check 清空
    def m3(d):
        d["per_check"] = {}
    r = probe("C per_check = {}（空字典）", m3)
    if r:
        results.append(r)
    print()

    # 恢复
    io.open(J, "w", encoding="utf-8", newline="\n").write(orig)
    rc1, _ = run_audit()
    print("[恢复后] 退出码 %d" % rc1)
    print()

    print("=" * 72)
    print("汇总")
    print("=" * 72)
    for label, rc, v in results:
        print("  %-32s 退出码 %-3d %s" % (label, rc, v))
    silent = [r for r in results if "静默" in r[2]]
    print()
    print("静默通过: %d / %d" % (len(silent), len(results)))


if __name__ == "__main__":
    main()
