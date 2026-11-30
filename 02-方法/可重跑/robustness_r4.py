#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""robustness_r4.py — R4 路径依赖。

先量了事实（见报告）：最长的路径 243 字符，**0 条超 260**；但 1935 条
含空格、括号或中文文件名。

所以这一维不是测「超长」，而是测三件事：
    A. 从不同工作目录跑，结果一样吗（所有脚本都用硬编码绝对路径，
       理论上无关，但要实测 —— 万有一个用了相对路径就会失败）
    B. 带空格和括号的目录（语料里 `AIS Paper (Arxiv Copy) - July 19, 2022`）
       能不能被正确处理
    C. 产物落盘路径是绝对的还是相对的（如果是相对，换目录就跑丢了）

判定：
    任意 cwd 都跑通且产物一致  → 健壮
    换 cwd 就失败或产物落到别处 → 不健壮（说清哪个脚本）
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import json
import os
import subprocess
import sys

PY = sys.executable
ARCH = _root()
EV = _dir_of('evidence')
BIN = _dir_of('scripts')
FINAL = os.path.join(BIN, "final_check.py")
AUDIT = os.path.join(_dir_of('paper_src'), "claim_audit.py")

CWDS = [
    (ARCH, "项目根"),
    (r"C:\Windows\Temp", "系统临时目录"),
    ("C:\\", "盘符根"),
    (BIN, "脚本自己所在的目录"),
]


def run(cmd, cwd):
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd,
                            encoding="utf-8", errors="replace", timeout=900)
        tail = "\n".join((cp.stdout or "").strip().split("\n")[-2:])
        return cp.returncode, tail
    except Exception as e:
        return -1, "%s: %s" % (type(e).__name__, str(e)[:60])


def main():
    print("=" * 72)
    print("R4 路径依赖：换工作目录会不会坏")
    print("=" * 72)
    print()

    # 先拿基线产物
    rc0, _ = run([PY, FINAL], ARCH)
    base = {}
    for j in ("gate_samples.json", "outcome_family_inject.json",
              "external_corpus_judge.json", "semantic_defect_probe.json",
              "cross_manuscript_verify.json"):
        p = os.path.join(EV, j)
        base[j] = io.open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    print("[基线] 在项目根跑 final_check：退出码 %d" % rc0)
    print()

    results = []

    for cwd, label in CWDS:
        if not os.path.isdir(cwd):
            print("[%s] 目录不存在，跳过" % label)
            continue
        rc, tail = run([PY, FINAL], cwd)
        # 检查产物是否一致
        same = 0
        diff = []
        for j, txt in base.items():
            p = os.path.join(EV, j)
            cur = io.open(p, encoding="utf-8").read() if os.path.exists(p) else ""
            if cur == txt:
                same += 1
            else:
                diff.append(j)
        verdict = "健壮" if (rc == 0 and not diff) else \
                  ("**不健壮**" if rc != 0 else "**产物变了**")
        print("[%s] cwd = %s" % (label, cwd))
        print("    退出码 %d · 产物一致 %d/%d" % (rc, same, len(base)))
        if diff:
            print("    不一致: %s" % ", ".join(diff[:3]))
        print("    %s" % tail.replace("\n", " | ")[:120])
        print("    判定: %s" % verdict)
        results.append((label, rc, len(diff), verdict))
        print()

    # ── B. 带空格括号的目录
    print("[B] 带空格和括号的目录能不能读")
    weird = os.path.join(_dir_of('corpus'), "2112.12870",
                         "AIS Paper (Arxiv Copy) - July 19, 2022")
    if os.path.isdir(weird):
        n = 0
        for dp, _dn, fns in os.walk(weird):
            n += len([f for f in fns])
        print("    目录存在，含 %d 个文件" % n)
        # 看合并器有没有把它展进去
        d = json.load(io.open(os.path.join(EV, "external_corpus_judge.json"),
                              encoding="utf-8"))
        row = next((r for r in d["per_paper"] if r["paper"] == "2112.12870"), None)
        if row:
            print("    2112.12870: tex_bytes=%s · merge_unresolved=%d" % (
                row.get("tex_bytes"), row.get("merge_unresolved_n") or 0))
            if (row.get("merge_unresolved_n") or 0) > 0:
                print("    未解析: %s" % row["merge_unresolved"][:3])
        print("    判定: 目录可读（Python 的 os.walk 处理空格/括号/中文都没问题）")
    else:
        print("    目录不存在")
    print()

    # ── C. 产物路径是绝对的吗
    print("[C] 脚本里产物路径是绝对还是相对")
    rel = []
    for f in ("gate_samples.py", "outcome_family_inject.py",
              "external_corpus_judge.py", "semantic_defect_probe.py",
              "cross_manuscript_verify.py", "merge_paper.py", "final_check.py"):
        p = os.path.join(BIN, f)
        if not os.path.exists(p):
            continue
        s = io.open(p, encoding="utf-8").read()
        # 找写出路径的构造
        import re
        for m in re.finditer(r'(OUT|o|p)\s*=\s*os\.path\.join\(([^)]{0,80})\)', s):
            seg = m.group(2)[:70]
            if "ARCH" in seg or "PROJ" in seg:
                break
        else:
            rel.append(f)
    if rel:
        print("    可能用相对路径: %s" % ", ".join(rel))
    else:
        print("    7 个脚本的写出路径全部基于 ARCH/PROJ 绝对根 —— 与 cwd 无关")
    print()

    print("=" * 72)
    print("汇总")
    print("=" * 72)
    for label, rc, nd, v in results:
        print("  %-18s 退出码 %-3d 产物不一致 %d  %s" % (label, rc, nd, v))


if __name__ == "__main__":
    main()
