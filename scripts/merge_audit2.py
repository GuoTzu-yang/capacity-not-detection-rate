#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""merge_audit2.py — S2 第二轮：查「合并器静默丢弃」对 100% 结论的影响。

发现的两个缺陷（读 external_corpus_judge.py 得到，非推测）：
    ① pick_main_tex 返回 cands[0]，而 cands 来自 os.walk —— 顺序不定。
       2112.12870 有两份 ais.tex（根目录 + 一个副本子目录），可能选到副本。
    ② flatten 展不开的 \\input **返回空串**，不报错、不记录。
       实测多篇有未解析的 \\input（tables/... / figures/...）。

对结论的威胁：
    §7 说 claims 拒绝 34/34、abstract 拒绝 27/27。
    **如果合并器丢了一个含 claims 章节的文件，那「缺 claims」就是合并器的假象。**

这个脚本回答：34 篇里，有多少篇实际发生了未解析的 \\input，
以及那些未解析的路径是不是「表格/图片」（通常不含 claims 章节）还是「正文分节」。
"""
import io
import os
import re
import sys

CORPUS = sys.argv[1]
INPUT_RE = re.compile(r"\\(?:input|include)\s*\{([^}]+)\}")
DOC_RE = re.compile(r"\\documentclass")

# 这些前缀通常是「不含正文论证」的资源
ASSET_HINTS = ("table", "tab", "fig", "figure", "figures", "tikz",
               "appendix", "app", "supp", "suppl", "ack")


def read(p):
    try:
        return io.open(p, encoding="utf-8", errors="ignore").read()
    except OSError:
        return ""


def classify(name):
    low = name.lower().replace("\\", "/")
    for h in ASSET_HINTS:
        if low.startswith(h + "/") or ("/" + h + "/") in low:
            return "asset"
    return "body"


def walk_paper(root):
    texs, mains = [], []
    for dp, _dn, fns in os.walk(root):
        for fn in fns:
            if not fn.lower().endswith(".tex"):
                continue
            p = os.path.join(dp, fn)
            texs.append(p)
            if DOC_RE.search(read(p)[:20000]):
                mains.append(p)
    return texs, mains


def flatten(path, root, seen, failed, depth=0):
    if depth > 8 or path in seen or not os.path.exists(path):
        return ""
    seen.add(path)
    txt = read(path)

    def repl(m):
        name = m.group(1).strip()
        for cand in (name, name + ".tex"):
            for base in (root, os.path.dirname(path)):
                p = os.path.join(base, cand)
                if os.path.exists(p):
                    return flatten(p, root, seen, failed, depth + 1)
        failed.append((name, classify(name)))
        return ""

    return INPUT_RE.sub(repl, txt)


def main():
    papers = sorted(d for d in os.listdir(CORPUS) if os.path.isdir(os.path.join(CORPUS, d)))
    print("%-14s %5s %5s %8s %8s %6s %6s" % ("paper", "tex", "mains", "in→root", "merged", "fail", "body?"))
    print("-" * 62)
    n_fail_paper = n_body_fail = 0
    detail = []
    for name in papers:
        root = os.path.join(CORPUS, name)
        texs, mains = walk_paper(root)
        if not mains:
            mains = [max(texs, key=os.path.getsize)] if texs else []
        if not mains:
            continue
        mainf = mains[0]
        failed = []
        merged = flatten(mainf, root, set(), failed)
        body_fail = [f for f in failed if f[1] == "body"]
        if failed:
            n_fail_paper += 1
        if body_fail:
            n_body_fail += 1
            detail.append((name, body_fail))
        print("%-14s %5d %5d %8d %8d %6d %6s" % (
            name, len(texs), len(mains), len(merged), len(merged),
            len(failed), "**是**" if body_fail else ""))

    print()
    print("有未解析 input 的篇: %d / %d" % (n_fail_paper, len(papers)))
    print("其中未解析的是**正文分节**而不是资源: %d 篇" % n_body_fail)
    print()
    if detail:
        print("=== 正文分节被丢的篇（这些才威胁 100% 结论）===")
        for name, bf in detail:
            print("  %-14s %s" % (name, [x[0] for x in bf][:5]))


if __name__ == "__main__":
    main()
