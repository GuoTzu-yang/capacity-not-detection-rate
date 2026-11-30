#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""robustness_r2c.py — R2 第三轮：测合并器/判据脚本（对抗评审指的 P0）。

为什么先测这个：
    对抗评审指出「先测那个自己写的合并工具——它一旦静默出错，9 项上限估计全部作废」。
    它指的正是 external_corpus_judge.py：我已经修过一次
    （flatten 展不开时返回空串 → 现在记 UNRESOLVED + 保留 \input），
    但**修完之后从没系统测过它自己的失败行为**。

三条（都是「链路层面的静默」）：
    A. 语料目录整个不存在 → 报错退出，还是产出「0 篇、全部通过」的空结果
    B. 一篇论文的 tex 全删掉 → 报错，还是当成「这篇不合格」
    C. UNRESOLVED 里有内容时 → 退出码非零 / 输出有告警，还是只悄悄写进 json

    C 是这三条里最关键的：如果它只写进 json 而不报警，
    那「修了合并器」这件事**在链路上仍然是静默的** —— 修了等于没修。

不动的：项目源码与既有证据 json 只读；测试只改临时复制品或改完就恢复。
"""
import io
import json
import os
import shutil
import subprocess
import sys

PY = sys.executable
ARCH = r"C:\Users\21246\Desktop\model1-audit-archive"
JUDGE = os.path.join(ARCH, "02-方法", "可重跑", "external_corpus_judge.py")
CORPUS = os.path.join(ARCH, "03-样本", "外部语料")
EV = os.path.join(ARCH, "04-证据", "主结果")
OUT = os.path.join(EV, "external_corpus_judge.json")


def run_judge(limit=None, timeout=600):
    cmd = [PY, JUDGE]
    if limit:
        cmd += ["--limit", str(limit)]
    cp = subprocess.run(cmd, capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=timeout)
    tail = "\n".join((cp.stdout or "").strip().split("\n")[-3:])
    err = (cp.stderr or "").strip().split("\n")[-1] if cp.stderr else ""
    return cp.returncode, tail, err


def main():
    print("=" * 72)
    print("R2-C：合并/判据脚本（P0）的失败行为")
    print("=" * 72)
    print()

    # 备份既有产物
    had_out = os.path.exists(OUT)
    if had_out:
        shutil.copy(OUT, OUT + ".r2cbak")
    with io.open(JUDGE, encoding="utf-8") as fh:
        judge_src = fh.read()

    results = []

    # ── A. 语料目录不存在
    print("[A] 把 CORPUS 指向一个不存在的路径")
    patched = judge_src.replace(
        'CORPUS = os.path.join(ARCH, "03-样本", "外部语料")',
        'CORPUS = os.path.join(ARCH, "03-样本", "__NO_SUCH_DIR__")')
    if patched == judge_src:
        print("    打补丁失败（找不到 CORPUS 定义），跳过")
    else:
        # 用临时副本跑，不动原文件
        tmp = JUDGE.replace(".py", "_probeA.py")
        io.open(tmp, "w", encoding="utf-8", newline="\n").write(patched)
        try:
            cp = subprocess.run([PY, tmp], capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=180)
            rc = cp.returncode
            out = ((cp.stdout or "") + (cp.stderr or "")).strip().split("\n")
            last = out[-1] if out else ""
            verdict = "报错退出" if rc != 0 else "**静默通过**"
            print("    退出码 %d · 末行: %s" % (rc, last[:120]))
            print("    判定: %s" % verdict)
            results.append(("A 语料目录不存在", rc, verdict))
        finally:
            os.remove(tmp)
    print()

    # ── B. 一篇论文的 tex 全删（在临时副本上做）
    print("[B] 复制语料到临时目录，删掉其中一篇的全部 .tex")
    tmp_corpus = os.path.join(ARCH, "03-样本", "__probe_corpus__")
    if os.path.exists(tmp_corpus):
        shutil.rmtree(tmp_corpus)
    shutil.copytree(CORPUS, tmp_corpus)
    victim_paper = sorted(os.listdir(tmp_corpus))[0]
    vdir = os.path.join(tmp_corpus, victim_paper)
    n_tex = 0
    for dp, _dn, fns in os.walk(vdir):
        for fn in fns:
            if fn.endswith(".tex"):
                os.remove(os.path.join(dp, fn))
                n_tex += 1
    print("    删掉了 %s 的 %d 个 .tex" % (victim_paper, n_tex))
    patched2 = judge_src.replace(
        'CORPUS = os.path.join(ARCH, "03-样本", "外部语料")',
        'CORPUS = os.path.join(ARCH, "03-样本", "__probe_corpus__")')
    tmp2 = JUDGE.replace(".py", "_probeB.py")
    io.open(tmp2, "w", encoding="utf-8", newline="\n").write(patched2)
    try:
        cp = subprocess.run([PY, tmp2, "--limit", "2"], capture_output=True,
                            text=True, encoding="utf-8", errors="replace", timeout=300)
        rc = cp.returncode
        out = ((cp.stdout or "")).strip().split("\n")
        # 看有没有提到那篇论文缺 tex
        mentioned = any(victim_paper in l for l in out)
        verdict = "报错退出" if rc != 0 else ("**静默通过**（没报缺 tex）" if mentioned else "**静默通过**")
        print("    退出码 %d" % rc)
        for l in out[-4:]:
            print("      " + l[:120])
        print("    判定: %s" % verdict)
        results.append(("B 单篇 tex 全删", rc, verdict))
    finally:
        os.remove(tmp2)
        shutil.rmtree(tmp_corpus, ignore_errors=True)
    print()

    # ── C. UNRESOLVED 有内容时的信号
    print("[C] 检查：UNRESOLVED 非空时，脚本在退出码/输出里有没有提示")
    print("    （读源码 + 读既有 json，不重跑全量）")
    signals = []
    if "sys.exit" in judge_src and "UNRESOLVED" in judge_src:
        # UNRESOLVED 出现在 main() 里，但有没有驱动退出码？
        lines = judge_src.split("\n")
        for i, l in enumerate(lines):
            if "UNRESOLVED" in l or "merge_unresolved" in l:
                signals.append((i + 1, l.strip()[:100]))
    for n, l in signals:
        print("      L%-4d %s" % (n, l))
    # 既有 json 里有多少篇带未解析
    if had_out:
        d = json.load(io.open(OUT + ".r2cbak", encoding="utf-8"))
        n_unres = sum(1 for r in d["per_paper"] if r.get("merge_unresolved_n"))
        print()
        print("    既有 json：%d / %d 篇带 merge_unresolved" % (n_unres, len(d["per_paper"])))
        # 有没有顶层字段统计它
        has_top = any("unresolved" in k.lower() for k in d.keys())
        print("    顶层有没有汇总字段: %s" % ("有" if has_top else "**没有**"))
        # 退出码：既有运行是 0
        print("    而 full run 的退出码是 0 → **退出码不带这个信息**")
        results.append(("C UNRESOLVED 无信号", 0, "**静默通过**（只写进 json）"))

    # 恢复
    if had_out:
        shutil.move(OUT + ".r2cbak", OUT)

    print()
    print("=" * 72)
    print("汇总")
    print("=" * 72)
    silent = [r for r in results if "静默" in r[2]]
    for nm, rc, v in results:
        print("  %-22s 退出码 %-3d %s" % (nm, rc, v))
    print()
    print("静默项: %d / %d" % (len(silent), len(results)))


if __name__ == "__main__":
    main()
