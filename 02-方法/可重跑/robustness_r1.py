#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""robustness_r1.py — R1 重跑一致性。

问题：同一条命令跑两次，产物字节是否相同？
      如果不相同，那「可复现」三个字就不成立——而这是整个项目的基础。

测法：
    1. 跑一次全链，记下所有证据 json 的 SHA-256
    2. 再跑一次，再记
    3. 逐个比对

判定的关键不是「跑通了」，而是「逐字节相同」。
    全部相同   → 健壮
    有文件不同 → 不健壮（列出哪几个、差在哪）
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import hashlib
import io
import os
import subprocess
import sys

PY = sys.executable
ARCH = _root()
EV = _dir_of('evidence')
FINAL = os.path.join(_dir_of('scripts'), "final_check.py")


def hashes():
    out = {}
    for fn in sorted(os.listdir(EV)):
        if not fn.endswith(".json"):
            continue
        p = os.path.join(EV, fn)
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()
        out[fn] = (h, os.path.getsize(p))
    return out


def main():
    print("=" * 72)
    print("R1 重跑一致性：同一命令两次，产物字节相同吗")
    print("=" * 72)
    print()

    print("[第 1 次]")
    cp = subprocess.run([PY, FINAL], capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=900)
    print("    退出码 %d" % cp.returncode)
    h1 = hashes()
    print()

    print("[第 2 次]")
    cp = subprocess.run([PY, FINAL], capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=900)
    print("    退出码 %d" % cp.returncode)
    h2 = hashes()
    print()

    print("=" * 72)
    print("逐文件比对")
    print("=" * 72)
    print("  %-38s %10s %6s" % ("文件", "字节", "一致?"))
    print("  " + "-" * 58)
    same = 0
    diff = []
    for fn in sorted(h1):
        a, sa = h1[fn]
        if fn not in h2:
            diff.append((fn, "第二次没有"))
            print("  %-38s %10d %6s" % (fn[:36], sa, "**消失**"))
            continue
        b, sb = h2[fn]
        if a == b:
            same += 1
            print("  %-38s %10d %6s" % (fn[:36], sa, "是"))
        else:
            diff.append((fn, "%s -> %s" % (a[:8], b[:8])))
            print("  %-38s %10d %6s" % (fn[:36], sa, "**否**"))
    print()
    print("  一致: %d / %d" % (same, len(h1)))
    if diff:
        print("  不一致的:")
        for fn, why in diff:
            print("    %-36s %s" % (fn, why))
    print()

    # 判定
    if not diff and cp.returncode == 0:
        print("判定: 健壮（两次逐字节相同）")
    else:
        print("判定: **不健壮**（有文件变化或退出码非零）")
    return 0 if not diff else 1


if __name__ == "__main__":
    sys.exit(main())
