#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""robustness_r2.py — R2 静默失败测试。

为什么要先测这一维：
    这份论文的核心论点是「静默丢弃比崩溃危险」——一个失败被吞掉，
    下游就把「没有」当成「不存在」。而我刚在合并器里找到一处
    （flatten 对展不开的 \\input 返回空串）。

    如果测试工具本身也有这个毛病，那这组实验就是在证明自己错了。

测法（每一条都可以单独重跑）：
    A. 证据文件缺失：把一个 json 改名，看 claim_audit 报错还是产出绿
    B. 证据文件截断：把 json 砍掉一半，看是 JSONDecodeError 还是静默
    C. 字段缺失：删掉一个必需键，看是 KeyError 还是静默返回默认值
    D. 值类型错：把数字换成字符串，看是比较失败还是转换后静默通过

判定标准：
    报错退出  → 健壮（fail loud）
    静默通过  → 不健壮（这正是论文反对的那种）
    部分通过  → 有条件健壮（说清哪部分静默）
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

PY = sys.executable
ARCH = _root()
EV = _dir_of('evidence')
AUDIT = os.path.join(_dir_of('paper_src'), "claim_audit.py")


def run_audit(cwd=None):
    """跑 claim_audit，返回 (退出码, 尾部输出)。"""
    cp = subprocess.run([PY, AUDIT], capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=180, cwd=cwd)
    tail = "\n".join((cp.stdout or "").strip().split("\n")[-3:])
    return cp.returncode, tail


def main():
    print("=" * 72)
    print("R2 静默失败测试")
    print("=" * 72)
    print()

    # 基线
    rc0, t0 = run_audit()
    print("[基线] 退出码 %d · %s" % (rc0, t0.replace("\n", " | ")))
    print()

    results = []

    # ── A. 证据文件缺失
    victim = os.path.join(EV, "gate_samples.json")
    bak = victim + ".r2bak"
    shutil.copy(victim, bak)
    os.remove(victim)
    try:
        rc, t = run_audit()
        verdict = "报错退出" if rc != 0 else "**静默通过**"
        print("[A 文件缺失] gate_samples.json 被移走")
        print("    退出码 %d · %s" % (rc, t.replace("\n", " | ")))
        print("    判定: %s" % verdict)
        results.append(("A 文件缺失", rc, verdict))
    finally:
        shutil.move(bak, victim)
    print()

    # ── B. 文件截断
    with io.open(victim, encoding="utf-8") as fh:
        original = fh.read()
    io.open(victim, "w", encoding="utf-8").write(original[: len(original) // 2])
    try:
        rc, t = run_audit()
        verdict = "报错退出" if rc != 0 else "**静默通过**"
        print("[B 文件截断] gate_samples.json 砍掉一半")
        print("    退出码 %d · %s" % (rc, t.replace("\n", " | ")))
        print("    判定: %s" % verdict)
        results.append(("B 文件截断", rc, verdict))
    finally:
        io.open(victim, "w", encoding="utf-8", newline="\n").write(original)
    print()

    # ── C. 字段缺失：删掉 gate_samples.json 里第一行的某个键
    try:
        data = json.loads(original)
        if isinstance(data, dict) and "rows" in data and data["rows"]:
            key = list(data["rows"][0].keys())[0]
            del data["rows"][0][key]
            io.open(victim, "w", encoding="utf-8", newline="\n").write(
                json.dumps(data, ensure_ascii=False, indent=2))
            rc, t = run_audit()
            verdict = "报错退出" if rc != 0 else "**静默通过**"
            print("[C 字段缺失] 删掉 rows[0] 的键 %r" % key)
            print("    退出码 %d · %s" % (rc, t.replace("\n", " | ")))
            print("    判定: %s" % verdict)
            results.append(("C 字段缺失", rc, verdict))
        else:
            print("[C 字段缺失] 结构不符，跳过")
    finally:
        io.open(victim, "w", encoding="utf-8", newline="\n").write(original)
    print()

    # ── D. 值类型错
    try:
        data = json.loads(original)
        if isinstance(data, dict):
            for k, v in data.items():
                if isinstance(v, int):
                    data[k] = "NOT_A_NUMBER"
                    break
            io.open(victim, "w", encoding="utf-8", newline="\n").write(
                json.dumps(data, ensure_ascii=False, indent=2))
            rc, t = run_audit()
            verdict = "报错退出" if rc != 0 else "**静默通过**"
            print("[D 类型错] 把一个整数顶层字段换成字符串")
            print("    退出码 %d · %s" % (rc, t.replace("\n", " | ")))
            print("    判定: %s" % verdict)
            results.append(("D 类型错", rc, verdict))
        else:
            print("[D 类型错] 顶层不是 dict，跳过")
    finally:
        io.open(victim, "w", encoding="utf-8", newline="\n").write(original)
    print()

    # ── 恢复确认
    rc1, t1 = run_audit()
    print("[恢复后] 退出码 %d · %s" % (rc1, t1.replace("\n", " | ")))
    print()

    print("=" * 72)
    print("汇总")
    print("=" * 72)
    silent = [r for r in results if "静默" in r[2]]
    for name, rc, v in results:
        print("  %-14s 退出码 %-3d %s" % (name, rc, v))
    print()
    print("静默通过的项: %d / %d" % (len(silent), len(results)))
    if silent:
        print("  → 这些是「失败被吞掉」的地方，比崩溃危险")


if __name__ == "__main__":
    main()
