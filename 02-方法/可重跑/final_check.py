#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""final_check.py — 全量核对：把档案里所有可重跑脚本逐个重跑，记录退出码与关键数。

为什么要有这一步：
    这 35 轮里改过十几个数字、五次工具、两次章节结构。**每一次改动之后我都重跑过局部**，
    但没有一次是从头把所有脚本跑一遍。**绿跑只证明它跑过的那棵树**——而树改过很多次。

本脚本做的事：
    1. 按依赖顺序跑 7 个脚本
    2. 记录每个的退出码、耗时、以及落盘 json 的关键字段
    3. 输出一张总表；任何非零退出都让本脚本非零
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import json
import os
import subprocess
import sys
import time

ARCH = _root()
RUN = _dir_of('scripts')
EV = _dir_of('evidence')
PAPER = _dir_of('paper_src')

STEPS = [
    ("gate_samples.py",            "gate_samples.json"),
    ("outcome_family_inject.py",   "outcome_family_inject.json"),
    ("external_corpus_judge.py",   "external_corpus_judge.json"),
    ("corpus_truncation_audit.py", None),
    ("semantic_defect_probe.py",   "semantic_defect_probe.json"),
    ("cross_manuscript_verify.py", "cross_manuscript_verify.json"),
    ("merge_paper.py",             None),
    ("submission_readiness.py", None),
]


def key_of(name, d):
    if not isinstance(d, dict):
        return ""
    if name.startswith("gate_samples"):
        return "n_valid=%s/%s" % (d.get("n_valid"), d.get("n_samples"))
    if name.startswith("outcome_family_inject"):
        r = d.get("results") or {}
        return "J4 +%s / J5 +%s / J8 +%s" % (
            (r.get("J4") or {}).get("delta"),
            (r.get("J5") or {}).get("delta"),
            (r.get("J8") or {}).get("delta"))
    if name.startswith("external_corpus_judge"):
        return "n_papers=%s, claims=%s" % (
            d.get("n_papers"),
            ((d.get("per_check") or {}).get("claims") or {}).get("fail_rate"))
    if name.startswith("semantic_defect_probe"):
        return "n_valid=%s/%s" % (d.get("n_valid"), d.get("n_variants"))
    if name.startswith("cross_manuscript_verify"):
        return "all_match=%s" % (d.get("all_match"),)
    return ""


def main():
    rows = []
    bad = 0
    print("%-30s %-6s %-7s %s" % ("脚本", "退出码", "耗时", "关键数"))
    # FRESHNESS：md -> 合并稿 -> tex -> pdf 的顺序对不对。
    #   为什么放第一道：它是唯一能发现「源改了、产物没重建」的检查。
    #   本轮实测过：摘要从 72 of 72 改成 50 of 50 之后，final_check 九个脚本
    #   全绿，而 paper.pdf 里仍是 72 —— 因为那九个脚本里没有 md2tex 和
    #   tex_compile，它们检查 PDF 却不重建 PDF。全绿的含义于是变成
    #   「旧的 PDF 是干净的」。
    fa = os.path.join(RUN, "freshness_audit.py")
    if os.path.exists(fa):
        t0 = time.time()
        # 用 --rebuild：这里是全链的第一步，必须先把 md -> 合并稿 -> tex -> pdf
        # 重建到一致，否则后面的 section_audit / pdf_lint 检查的是旧 PDF。
        cp = subprocess.run([sys.executable, fa, "--force"], capture_output=True,
                            text=True, encoding="utf-8", cwd=RUN)
        sec = time.time() - t0
        tail = [ln for ln in (cp.stdout or "").split("\n") if ln.strip()][-1:]
        print("%-30s %-6d %6.1fs  %s" % ("freshness_audit.py", cp.returncode, sec,
                                         (tail[0] if tail else "")[:58]))
        if cp.returncode != 0:
            bad += 1
            for ln in (cp.stdout or "").split("\n"):
                if ln.strip().startswith("- ") or "**" in ln:
                    print("    " + ln.strip()[:110])
            print("    run: python freshness_audit.py --rebuild")
        rows.append(dict(script="freshness_audit.py", exit=cp.returncode,
                         sec=round(sec, 1), note=(tail[0] if tail else "")))
    else:
        print("%-30s %-6s          %s" % ("freshness_audit.py", "SKIP", "not present"))

    print("-" * 92)
    for script, json_name in STEPS:
        p = os.path.join(RUN, script)
        t0 = time.time()
        cp = subprocess.run([sys.executable, p], capture_output=True, text=True,
                            encoding="utf-8", cwd=RUN)
        sec = time.time() - t0
        note = ""
        jp = os.path.join(EV, json_name) if json_name else None
        if jp and os.path.exists(jp):
            try:
                note = key_of(json_name, json.load(io.open(jp, encoding="utf-8")))
            except Exception as e:                            # noqa: BLE001
                note = "json read err: %r" % (e,)
        elif json_name:
            note = "**json missing**"
        ok = cp.returncode == 0
        # SKIP-CONTRACT：退出码 2 = 「缺外部依赖，明确跳过」，不算失败。
        # 为什么要有这个约定：
        #   gate_samples 需要**被审计系统**的 gate 模块（另一个项目，不随本仓库分发）；
        #   external_corpus_judge 需要 34 篇 arXiv 语料（第三方版权，不随本仓库分发）。
        #   在开发者机器上它们能跑；在一个干净的 clone 里不能。
        #   一个「明确跳过」比一个假的「通过」诚实 —— 所以不把它们藏起来，
        #   也不让它们把整条链染红。
        skipped = cp.returncode == 2
        if not ok and not skipped:
            bad += 1
        print("%-30s %-6s %6.1fs  %s" % (
            script,
            ("SKIP" if skipped else str(cp.returncode)),
            sec,
            note if not skipped else "needs an external dependency (see README)"))
        if not ok and not skipped:
            print("    stderr: " + (cp.stderr or "")[-300:].replace("\n", " "))
        rows.append(dict(script=script, exit=cp.returncode, sec=round(sec, 1),
                         note=("SKIP" if skipped else note)))

    # 断言核
    print("-" * 92)
    ca = os.path.join(PAPER, "claim_audit.py")
    t0 = time.time()
    cp = subprocess.run([sys.executable, ca], capture_output=True, text=True, encoding="utf-8")
    sec = time.time() - t0
    last = [ln for ln in (cp.stdout or "").split("\n") if "检查" in ln]
    print("%-30s %-6d %6.1fs  %s" % ("claim_audit.py", cp.returncode, sec,
                                     (last[0] if last else "")[:60]))
    if cp.returncode != 0:
        bad += 1
        print("    " + (cp.stdout or "")[-400:].replace("\n", " "))
    rows.append(dict(script="claim_audit.py", exit=cp.returncode, sec=round(sec, 1),
                     note=(last[0] if last else "")))

    # SECTION-AUDIT：核对「md 的每一部分是否都印进了 PDF」。
    #   为什么加这一道：md2tex 曾把 \begin{abstract} 排在 \maketitle 之后，
    #   elsarticle 不打印它，而 LaTeX 不报错也不警告 —— 于是
    #   191 条断言全过、错误 0、Overfull 0、无空白页，**而论文没有摘要**。
    #   四道检查全绿，没有一个在问「每一部分是否印出来了」。
    print("-" * 92)
    sa = os.path.join(RUN, "section_audit.py")
    if os.path.exists(sa):
        t0 = time.time()
        cp = subprocess.run([sys.executable, sa], capture_output=True, text=True,
                            encoding="utf-8", cwd=RUN)
        sec = time.time() - t0
        tail = [ln for ln in (cp.stdout or "").split("\n") if ln.strip()][-1:]
        # 与主循环同一条 SKIP-CONTRACT：2 表示缺外部依赖（这里是 pdftotext），
        # 不是失败。少了这一句，pdf_lint / section_audit 的 SKIP 会被算成红的。
        _skip1 = cp.returncode == 2
        print("%-30s %-6s %6.1fs  %s" % (
            "section_audit.py",
            ("SKIP" if _skip1 else str(cp.returncode)), sec,
            (tail[0] if tail else "")[:58] if not _skip1 else "needs pdftotext (see README)"))
        if cp.returncode != 0 and not _skip1:
            bad += 1
            for ln in (cp.stdout or "").split("\n"):
                if "**" in ln or "缺" in ln or "mismatch" in ln:
                    print("    " + ln.strip()[:110])
        rows.append(dict(script="section_audit.py", exit=cp.returncode,
                         sec=round(sec, 1), note=(tail[0] if tail else "")))
    else:
        print("%-30s %-6s          %s" % ("section_audit.py", "SKIP", "not present"))

    # PDF-LINT：符号层。查哨兵泄漏、LaTeX 命令泄漏、空参数、括号配对、
    #   字面波浪号。
    #   为什么加这一道：我用哨兵串给不换行空格占位，\x02 被剥掉后 PDF 上印出
    #   "Fig.TILDE7"，而当时 tex_compile 错误 0、Overfull 0、191 条断言全过、
    #   section_audit 全过 —— 唯一跑过的检查是 grep "Fig.~"，它也是 0 处。
    #   「A 消失」和「A 被 B 替换」在「A 不在」这个判据下是同一个结果。
    print("-" * 92)
    pl = os.path.join(RUN, "pdf_lint.py")
    if os.path.exists(pl):
        t0 = time.time()
        cp = subprocess.run([sys.executable, pl], capture_output=True, text=True,
                            encoding="utf-8", cwd=RUN)
        sec = time.time() - t0
        tail = [ln for ln in (cp.stdout or "").split("\n") if ln.strip()][-1:]
        _skip2 = cp.returncode == 2
        print("%-30s %-6s %6.1fs  %s" % (
            "pdf_lint.py",
            ("SKIP" if _skip2 else str(cp.returncode)), sec,
            (tail[0] if tail else "")[:58] if not _skip2 else "needs pdftotext (see README)"))
        if cp.returncode != 0 and not _skip2:
            bad += 1
            for ln in (cp.stdout or "").split("\n"):
                if "**" in ln:
                    print("    " + ln.strip()[:110])
        rows.append(dict(script="pdf_lint.py", exit=cp.returncode,
                         sec=round(sec, 1), note=(tail[0] if tail else "")))
    else:
        print("%-30s %-6s          %s" % ("pdf_lint.py", "SKIP", "not present"))

    print()
    # SKIP-SUMMARY：把跳过的脚本单独列一行。
    #   千问指出：退出码 2 与「静默失败」在行为上同形 —— 都没做事、都没报错。
    #   区别只在有没有明说。这篇论文的核心论点正是「静默丢弃比崩溃危险」，
    #   所以这一行不是礼貌，是自洽性要求。
    _skipped = [r["script"] for r in rows if r.get("exit") == 2]
    if _skipped:
        print()
        print("SKIPPED (exit 2 = external dependency missing, NOT a code error):")
        for _n in _skipped:
            print("  - " + _n)
        print("  These verify the audited system or the external corpus; neither is")
        print("  bundled. They report absence rather than failing, and REPRODUCE.md")
        print("  says how to point them at the system with AUDITEE_ROOT.")
    else:
        print()
        print("SKIPPED: none -- every check ran against data present in this package.")
    print("总计 %d 个脚本，非零退出 %d 个" % (len(rows), bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
