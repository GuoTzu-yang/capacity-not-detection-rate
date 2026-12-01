#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""robustness_r7.py — R7 失败恢复。

和 R2 的区别：
    R2 测的是「单个脚本拿到坏输入时怎么办」（删一个 json，核报 MISSING）。
    R7 测的是「整条链在缺东西的时候，会不会自己骗自己」——
    也就是：**全链跑完是绿的，但绿得没有意义。**

三种破坏，按「能不能自愈」排：
    A. 删一个证据 json        → final_check 会重新生成它 → 应该自愈
    B. 删一个证据 json 且禁止生成 → 只跑核 → 应该报错（R2 已证）
    C. 删语料目录（不可重新生成的）→ 跑全链 → **这一条最关键**：
       如果合并脚本发现语料没了就返回空结果，而 final_check 只看退出码，
       那整条链会「绿着」报告一个没有语料的结论。

判定：
    报错退出           → 健壮（fail loud）
    自愈（重新生成）    → 健壮（但有前提：生成脚本本身没坏）
    **绿着但结果失真** → 不健壮（这就是论文反对的那种）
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
CORPUS = _dir_of('corpus')
BIN = _dir_of('scripts')
JUDGE = os.path.join(BIN, "external_corpus_judge.py")
FINAL = os.path.join(BIN, "final_check.py")
AUDIT = os.path.join(_dir_of('paper_src'), "claim_audit.py")


def run(cmd, timeout=900):
    cp = subprocess.run(cmd, capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=timeout)
    tail = "\n".join((cp.stdout or "").strip().split("\n")[-3:])
    return cp.returncode, tail


def main():
    print("=" * 72)
    print("R7 失败恢复：缺东西的时候，链会不会自己骗自己")
    print("=" * 72)
    print()

    results = []

    # ── A. 删一个证据 json，跑全链（应该自愈）
    victim = os.path.join(EV, "kneed_all30.json")
    bak = victim + ".r7bak"
    print("[A] 删掉 kneed_all30.json，跑全链")
    if os.path.exists(victim):
        shutil.copy(victim, bak)
        os.remove(victim)
        try:
            rc, tail = run([PY, FINAL])
            regenerated = os.path.exists(victim)
            verdict = ("自愈（重新生成）" if (rc == 0 and regenerated)
                       else ("报错退出" if rc != 0 else "**绿着但没重新生成**"))
            print("    退出码 %d · 重新生成: %s" % (rc, regenerated))
            print("    %s" % tail.replace("\n", " | ")[:140])
            print("    判定: %s" % verdict)
            results.append(("A 删证据+跑全链", rc, verdict))
        finally:
            if not os.path.exists(victim) and os.path.exists(bak):
                shutil.move(bak, victim)
            elif os.path.exists(bak):
                os.remove(bak)
    else:
        print("    文件不存在，跳过")
    print()

    # ── B. 删证据，只跑核（不该自愈，应该报错）
    print("[B] 删掉 kneed_all30.json，只跑核（不跑生成）")
    if os.path.exists(victim):
        shutil.copy(victim, bak)
        os.remove(victim)
        try:
            rc, tail = run([PY, AUDIT])
            verdict = "报错退出" if rc != 0 else "**静默通过**"
            print("    退出码 %d" % rc)
            print("    %s" % tail.replace("\n", " | ")[:140])
            print("    判定: %s" % verdict)
            results.append(("B 删证据+只跑核", rc, verdict))
        finally:
            shutil.move(bak, victim)
    print()

    # ── C. 删语料目录，跑全链（不可自愈 —— 最关键）
    print("[C] 把语料目录整个移走，跑全链（语料不可重新生成）")
    corpus_bak = CORPUS + "__r7bak"
    if os.path.isdir(CORPUS):
        shutil.move(CORPUS, corpus_bak)
        try:
            rc, tail = run([PY, FINAL])
            # 关键：看合并脚本自己怎么说
            rcj, tailj = run([PY, JUDGE], timeout=300)
            verdict = "报错退出" if rc != 0 else "**绿着但结果失真**"
            print("    final_check 退出码 %d" % rc)
            print("      %s" % tail.replace("\n", " | ")[:160])
            print("    external_corpus_judge 单独跑:")
            print("      退出码 %d · %s" % (rcj, tailj.replace("\n", " | ")[:130]))
            print("    判定: %s" % verdict)
            results.append(("C 删语料+跑全链", rc, verdict))
        finally:
            shutil.move(corpus_bak, CORPUS)
    print()

    # 恢复后确认
    print("[恢复后]")
    rc, _ = run([PY, FINAL])
    print("    final_check 退出码 %d" % rc)
    print()

    print("=" * 72)
    print("汇总")
    print("=" * 72)
    for nm, rc, v in results:
        print("  %-24s 退出码 %-3d %s" % (nm, rc, v))
    bad = [r for r in results if "失真" in r[2] or "静默" in r[2]]
    print()
    print("不健壮项: %d" % len(bad))


if __name__ == "__main__":
    main()
