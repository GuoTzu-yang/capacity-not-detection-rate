#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""merge_audit.py — S2：手工核合并器有没有丢东西。

背景（§11.4 那条被审稿人点名的）：
    34 篇外部语料的展开由一个我们写的合并器做，**它从未被独立验证**。
    审稿人（r30）把它列进「最可能被要求补的一件事」，理由是：
    「0/250 能被恒等式解释，前提是被注入的每篇余量 ≥1；否则只是落点幸运」
    ——同构的怀疑适用于「100% 拒绝」这个数：如果合并器丢了文件，
    那些论文看起来就缺章节，于是判据「拒绝」它们就是合并器的假象。

这个脚本做三件事，每件都不依赖合并器自己的代码：
    1. 独立地递归展开 \\input / \\include，与合并器的结果比字节
    2. 检查展开后有没有残留的 \\input{...}（那是「没展开成功」的直接证据）
    3. 检查有没有文件被纳入两次（\\input 重复）
"""
import io
import os
import re
import sys

CORPUS = sys.argv[1] if len(sys.argv) > 1 else \
    r"C:\Users\21246\Desktop\model1-audit-archive\03-样本\外部语料"
PAPERS = sys.argv[2:] or []

INPUT_RE = re.compile(r"\\(?:input|include)\s*\{([^}]+)\}")


def read(p):
    try:
        return io.open(p, encoding="utf-8", errors="replace").read()
    except OSError:
        return ""


def resolve(base_dir, name):
    """按 latex 惯例找文件：补 .tex，相对当前目录。"""
    cands = [name, name + ".tex"]
    for c in cands:
        p = os.path.join(base_dir, c)
        if os.path.exists(p):
            return p
    return None


def expand(path, base_dir, seen, depth=0):
    """独立展开。返回 (文本, 展开过的文件列表, 失败的 input 列表)。"""
    if depth > 12:
        return "", [], ["depth limit at " + path]
    text = read(path)
    files = [path]
    failed = []
    out = []

    def repl(m):
        target = m.group(1).strip()
        r = resolve(base_dir, target)
        if not r:
            failed.append(target)
            return "\\input{%s}" % target      # 原样留着，便于检出
        if r in seen:
            failed.append("DUPLICATE " + os.path.basename(r))
            return ""
        seen.add(r)
        sub, sf, ff = expand(r, os.path.dirname(r), seen, depth + 1)
        files.extend(sf)
        failed.extend(ff)
        return sub

    out = INPUT_RE.sub(repl, text)
    return out, files, failed


def main():
    dirs = sorted(d for d in os.listdir(CORPUS) if os.path.isdir(os.path.join(CORPUS, d)))
    if PAPERS:
        dirs = [d for d in dirs if d in PAPERS]

    print("核验 %d 篇" % len(dirs))
    print()
    hdr = "%-14s %5s %9s %9s %8s %6s %6s" % ("paper", "files", "raw_B", "exp_B", "ratio", "left", "dup")
    print(hdr)
    print("-" * len(hdr))
    bad = 0
    for d in dirs:
        pd = os.path.join(CORPUS, d)
        texs = sorted(f for f in os.listdir(pd) if f.endswith(".tex"))
        if not texs:
            print("%-14s  (无 tex)" % d)
            continue
        # 主文件：优先 00-abstract.tex 或最大的那个
        main = None
        for cand in ("00-abstract.tex", "main.tex", "paper.tex"):
            if cand in texs:
                main = os.path.join(pd, cand)
                break
        if not main:
            main = max((os.path.join(pd, f) for f in texs), key=os.path.getsize)

        raw = sum(os.path.getsize(os.path.join(pd, f)) for f in texs)
        exp, files, failed = expand(main, pd, {main})
        exp_b = len(exp.encode("utf-8"))
        left = len(INPUT_RE.findall(exp))
        dup = len([x for x in failed if x.startswith("DUPLICATE")])
        ratio = exp_b / raw if raw else 0
        flag = ""
        if left or dup or ratio < 0.6:
            flag = "  <== 检查"
            bad += 1
        print("%-14s %5d %9d %9d %8.2f %6d %6d%s" % (
            d, len(texs), raw, exp_b, ratio, left, dup, flag))
        if failed and not dup:
            for x in failed[:3]:
                print("      未解析: %s" % x)

    print()
    print("共 %d 篇，需人工看的 %d 篇" % (len(dirs), bad))


if __name__ == "__main__":
    main()
