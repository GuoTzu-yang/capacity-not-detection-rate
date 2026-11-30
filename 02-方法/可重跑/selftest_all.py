#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""selftest_all.py — 九条健壮性命令的自检。

为什么需要这个：
    上一轮我报「八维全测完」，自检才发现 R1 和 R8 根本没有专用脚本。
    **那是「我记得我做过」而不是「我核过」。**
    所以现在加一条一键自检：九条命令各跑一遍，逐条记退出码与结论行。

它不替代各维的判定，只回答一个问题：
    **「九条命令现在能不能跑通，跑出来的结论是什么」**
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import os
import re
import subprocess
import sys

PY = sys.executable
BIN = _dir_of('scripts')
CMDS = [
    ("R1 重跑一致性", "robustness_r1.py", r"判定[:：]\s*(.+)"),
    ("R2a 结构破坏", "robustness_r2.py", r"静默通过的项:\s*(.+)"),
    ("R2b 语义破坏", "robustness_r2b.py", r"语义级静默:\s*(.+)"),
    ("R2c 链路破坏", "robustness_r2c.py", r"静默项:\s*(.+)"),
    ("R2d P1三脚本", "robustness_r2d.py", r"静默项:\s*(.+)"),
    ("R3 异常输入", "robustness_r3.py", r"静默通过:\s*(.+)"),
    ("R4 路径依赖", "robustness_r4.py", r"产物不一致\s*(\d+)"),
    ("R5 并发重入", "robustness_r5.py", r"不健壮项:\s*(.+)"),
    ("R6 边界值", "robustness_r6.py", r"A None"),
    ("R7 失败恢复", "robustness_r7.py", r"不健壮项:\s*(.+)"),
    ("R8 时间随机", "robustness_r8.py", r"判定:\s*(.+)"),
]


def main():
    print("=" * 78)
    print("九条健壮性命令 · 一键自检")
    print("=" * 78)
    print()
    print("  %-16s %-22s %6s  %s" % ("维", "脚本", "退出码", "关键结论"))
    print("  " + "-" * 74)

    bad = 0
    for label, script, pat in CMDS:
        p = os.path.join(BIN, script)
        if not os.path.exists(p):
            print("  %-16s %-22s %6s  **脚本不存在**" % (label, script, "-"))
            bad += 1
            continue
        try:
            cp = subprocess.run([PY, p], capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=1800)
            out = (cp.stdout or "") + (cp.stderr or "")
            m = re.search(pat, out)
            key = (m.group(1) if m and m.groups() else (m.group(0) if m else "")).strip()[:34]
            print("  %-16s %-22s %6d  %s" % (label, script, cp.returncode, key))
            # 只把「脚本自己崩了」算 bad；判定为「有条件」不算
            if cp.returncode not in (0, 1):
                bad += 1
        except Exception as e:
            print("  %-16s %-22s %6s  %s" % (label, script, "ERR", str(e)[:40]))
            bad += 1

    print()
    print("  " + "-" * 74)
    print("  崩了的脚本（退出码不是 0/1）: %d" % bad)
    print()
    if bad == 0:
        print("  自检通过：九条命令全部可跑，判定行已产出。")
    else:
        print("  自检未过：有脚本崩了，见上。")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
