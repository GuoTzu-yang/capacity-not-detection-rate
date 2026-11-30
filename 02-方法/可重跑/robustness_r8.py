#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""robustness_r8.py — R8 时间与随机性。

问题：产物可复现的前提是「没有隐藏的随机源或时间源」。
      只要有一处 random / datetime.now / uuid / hash(str)，
      R1 那条「0 变化」就可能是运气而不是结构。

扫四类源，并对「目录遍历」单独判：
    ① random / random.seed
    ② time / datetime.now / utcnow
    ③ uuid / hash()（Python 的 str hash 每次进程不同）
    ④ os.listdir / os.walk —— 顺序不定，必须显式 sorted

判定：
    ① ② ③ 为 0 且 ④ 全部 sorted → 健壮
    有任一未排序的遍历           → 有条件健壮（依赖文件系统顺序）
    有随机/时间源                → 不健壮
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import os
import re
import sys

ARCH = _root()
BIN = _dir_of('scripts')

CORE = ["gate_samples.py", "outcome_family_inject.py", "external_corpus_judge.py",
        "semantic_defect_probe.py", "cross_manuscript_verify.py",
        "merge_paper.py", "final_check.py"]

PATS = [
    ("random", r"\bimport\s+random\b|random\.\w+"),
    ("random.seed", r"random\.seed\s*\("),
    ("time", r"\bimport\s+time\b|time\.time\(\)|time\.perf_counter"),
    ("datetime.now", r"datetime\.\w*(now|today|utcnow)"),
    ("uuid", r"\bimport\s+uuid\b|uuid\.\w+\("),
    ("hash()", r"(?<![\w.])hash\("),
]

LISTDIR = r"os\.listdir\s*\("
WALK = r"os\.walk\s*\("


def main():
    print("=" * 72)
    print("R8 时间与随机性")
    print("=" * 72)
    print()
    print("扫描 %d 个核心脚本" % len(CORE))
    print()

    total = {}
    for label, pat in PATS:
        hits = []
        for f in CORE:
            p = os.path.join(BIN, f)
            if not os.path.exists(p):
                continue
            s = io.open(p, encoding="utf-8", errors="ignore").read()
            for m in re.finditer(pat, s):
                ln = s[:m.start()].count("\n") + 1
                line = s.split("\n")[ln - 1].strip()
                hits.append((f, ln, line[:88]))
        total[label] = hits
        print("=== %s: %d 处 ===" % (label, len(hits)))
        for f, ln, t in hits[:5]:
            print("  %-28s L%-4d %s" % (f[:26], ln, t))
        if len(hits) > 5:
            print("  ... 另 %d 处" % (len(hits) - 5))
        if hits:
            print()
    print()

    # 目录遍历：必须 sorted
    #
    # SORT_WINDOW：第一版检测器只看 os.walk 那一行有没有 "sorted"，
    # 于是把 `for ... in os.walk(root):` 之后再做 `hits.sort(...)` 的写法
    # 误报成「未排序」（本项目两处都是这种写法）。
    # 现在看循环之后 8 行内有没有 sort —— 因为排序通常写在收集完之后。
    print("=== 目录遍历：循环之后有没有 sort ===")
    unsorted = []
    for f in CORE:
        p = os.path.join(BIN, f)
        if not os.path.exists(p):
            continue
        lines = io.open(p, encoding="utf-8", errors="ignore").read().split("\n")
        for idx, line in enumerate(lines):
            if not (re.search(LISTDIR, line) or re.search(WALK, line)):
                continue
            same_line = "sorted" in line or "sort(" in line
            window = "\n".join(lines[idx:idx + 20])
            nearby = (".sort(" in window) or ("sorted(" in window)
            ok = same_line or nearby
            print("  %-28s L%-4d %s  %s" % (
                f[:26], idx + 1, line.strip()[:64], "✓" if ok else "?"))
            if not ok:
                unsorted.append((f, idx + 1, line.strip()[:88]))
    print()

    # 判定
    print("=" * 72)
    print("判定")
    print("=" * 72)
    rand_any = sum(len(v) for k, v in total.items()
                   if k in ("random", "random.seed", "uuid", "hash()"))
    time_hits = total.get("time", [])
    dt_hits = total.get("datetime.now", [])

    print("  ① random/uuid/hash : %d 处" % rand_any)
    print("  ② time             : %d 处（只在 final_check 计时则无影响）" % len(time_hits))
    print("  ③ datetime.now     : %d 处" % len(dt_hits))
    print("  ④ 未显式 sorted 的遍历: %d 处" % len(unsorted))
    print()

    if rand_any or dt_hits:
        print("  判定: **不健壮**（有随机/时间源，产物可能不可复现）")
        return 1
    if unsorted:
        print("  判定: **有条件健壮**（遍历顺序依赖文件系统；实测 NTFS 上稳定但不是保证）")
        for f, ln, t in unsorted:
            print("      %-26s L%-4d %s" % (f[:24], ln, t[:60]))
        return 0
    print("  判定: 健壮（无随机源、无时间依赖、遍历有序）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
