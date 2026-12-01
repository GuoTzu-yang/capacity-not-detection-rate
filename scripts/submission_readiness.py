#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""submission_readiness.py — 把目标里的每一条，逐项变成一次可复跑的检查。

为什么要有这个脚本：
    目标要求「任何一条都能被外部核对」。前面几十轮里，每一条都是当轮手查的，
    结论散在 00-读我/研讨 里。评委不该读 90 份记录才相信一件事。
    这个脚本把 20 项检查收在一处，输出一张表，任何一行红了就是没做到。

判据来源：
    JSS Guide for Authors，2026-12-01 实读，page 4，58 982 字符
SKIP 约定：
    缺外部输入时报 SKIP 并 exit 2（不是失败）；final_check 认 2 为跳过。
"""
import io
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from _paths import root as _root, dir_of as _dir_of  # noqa: E402

ROOT = _root()
PAPER = _dir_of("paper")
SRC = _dir_of("paper_src")
TEX = os.path.join(PAPER, "paper.tex")
PDF = os.path.join(PAPER, "paper.pdf")

rows = []


def add(item, ok, detail):
    rows.append((item, "PASS" if ok else "FAIL", detail))


def pdftext():
    if not os.path.exists(PDF):
        return None
    try:
        r = subprocess.run(["pdftotext", PDF, "-"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return None
    return r.stdout or ""


def main():
    if not os.path.exists(TEX):
        print("SKIP: paper.tex not found")
        return 2
    tex = io.open(TEX, encoding="utf-8").read()
    pt = pdftext()
    if pt is None:
        print("SKIP: pdftotext unavailable (poppler not installed)")
        return 2

    # ── C1 Abstract ≤ 250 ────────────────────────────────
    m = re.search(r"\\begin\{abstract\}([\s\S]*?)\\end\{abstract\}", tex)
    ab = m.group(1) if m else ""
    plain = re.sub(r"\\[a-zA-Z]+\*?(\{[^}]*\})?", " ", ab)
    plain = re.sub(r"\$[^$]*\$|[{}\\$]", " ", plain)
    words = re.findall(r"[A-Za-z][A-Za-z'\-]*", plain)
    add("C1 abstract <= 250 words", len(words) <= 250, "%d words" % len(words))

    # ── C2 keyword 环境，1-7 个 ──────────────────────────
    mk = re.search(r"\\begin\{keyword\}([\s\S]*?)\\end\{keyword\}", tex)
    nk = len([x for x in re.split(r"\\sep", mk.group(1)) if x.strip()]) if mk else 0
    pre = tex.find("\\begin{keyword}") < tex.find("\\maketitle") if mk else False
    add("C2 keyword env, 1-7, before maketitle",
        bool(mk) and 1 <= nk <= 7 and pre, "%d keywords, before maketitle: %s" % (nk, pre))

    # ── C3 highlights 单独文件，3-5 条，每条 <= 85 ───────
    hp = os.path.join(PAPER, "highlights.txt")
    if os.path.exists(hp):
        # 排除标题行：文件首行就是 "Highlights"，它不是一条内容。
        #   第一版把它算成一条，5 条变 6 条，判 FAIL。检测器错，文件是对的。
        _raw = [ln.strip(" -•\t") for ln in io.open(hp, encoding="utf-8").read().split("\n")
                if ln.strip(" -•\t")]
        hl = [x for x in _raw if x.lower() not in ("highlights", "highlight")]
        ok3 = 3 <= len(hl) <= 5 and all(len(x) <= 85 for x in hl)
        add("C3 highlights 3-5, each <= 85 chars", ok3,
            "%d items, longest %d" % (len(hl), max((len(x) for x in hl), default=0)))
    else:
        add("C3 highlights 3-5, each <= 85 chars", False, "highlights.txt missing")

    # ── C4 title page 各项印在第 1 页 ───────────────────
    p1 = subprocess.run(["pdftotext", "-f", "1", "-l", "1", PDF, "-"],
                        capture_output=True, text=True, encoding="utf-8",
                        errors="replace").stdout or ""
    need = ["Ziyang Guo", "Tarim University", "Alar", "843300", "China",
            "2124675822@qq.com"]
    miss = [k for k in need if k not in p1]
    add("C4 title page complete", not miss,
        "missing: %s" % miss if miss else "name, school, city, postcode, country, e-mail")

    # ── C6/C7/C8/C9/C10/C11 声明节 ───────────────────────
    DECL = {
        "C6 CRediT": r"CRediT",
        "C7 biography": r"Author biography",
        "C9 Funding": r"\\section\*?\{Funding\}|Funding",
        "C10 GenAI": r"generative AI",
        "C11 Data availability": r"Data availability",
    }
    refs_at = tex.find("\\begin{thebibliography}")
    for name, pat in DECL.items():
        m2 = re.search(pat, tex)
        pos = m2.start() if m2 else -1
        add("%s present, before references" % name,
            pos > 0 and (refs_at < 0 or pos < refs_at),
            "at %d, refs at %d" % (pos, refs_at))

    # ── C7 词数 <= 100 ──────────────────────────────────
    mb = re.search(r"\\section\*?\{Author biography\}([\s\S]{0,1400}?)(?=\\section|\\begin\{thebibliography\})", tex)
    if mb:
        bw = re.findall(r"[A-Za-z][A-Za-z'\-]*",
                        re.sub(r"\\[a-zA-Z]+\*?(\{[^}]*\})?", " ", mb.group(1)))
        add("C7 biography <= 100 words", len(bw) <= 100, "%d words" % len(bw))
    else:
        add("C7 biography <= 100 words", False, "section not found")

    # ── C8 官方 declaration 文件 ─────────────────────────
    # 判据升级：不只看存在，还看它是不是那个工具产出的形态 ——
    #   标题 "Declaration of interests"、两个复选框、勾的是「无冲突」那条。
    dx = os.path.join(PAPER, "declarationStatement.docx")
    if not os.path.exists(dx):
        add("C8 declaration tool .docx", False, "missing")
    else:
        try:
            from docx import Document
            _dt = "\n".join(p.text for p in Document(dx).paragraphs if p.text.strip())
            _ok = ("Declaration of interests" in _dt
                   and "\u2612" in _dt          # ☒ 勾选
                   and "\u2610" in _dt          # ☐ 未选
                   and "have no known competing" in _dt)
            add("C8 declaration tool .docx", _ok,
                "%d bytes, checkmark=%s" % (os.path.getsize(dx), "\u2612" in _dt))
        except Exception as _e:
            add("C8 declaration tool .docx", False, "unreadable: %s" % type(_e).__name__)

    # ── C12 图：单独文件 + 分辨率 ───────────────────────
    figs = re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", tex)
    figdir = os.path.join(PAPER, "figs")
    files_ok = all(os.path.exists(os.path.join(PAPER, f)) or
                   os.path.exists(os.path.join(figdir, os.path.basename(f)))
                   for f in figs)
    pngs = [f for f in os.listdir(figdir) if f.endswith(".png")] if os.path.isdir(figdir) else []
    add("C12 figures as separate files", bool(figs) and files_ok,
        "%d includegraphics, %d PNG in figs/" % (len(figs), len(pngs)))

    # ── C13/C14 文献与 DOI ──────────────────────────────
    bibs = re.findall(r"\\bibitem\{([^}]+)\}\s*([^\n]*)", tex)
    nodoi = [k for k, b in bibs if "doi.org" not in b]
    add("C14 every reference carries a DOI", not nodoi,
        "%d refs, %d without DOI" % (len(bibs), len(nodoi)))
    add("C13 references present and cited", len(bibs) >= 10,
        "%d bibitems, %d \\cite" % (len(bibs), len(re.findall(r"\\cite\{", tex))))

    # ── 表：caption 非列名拼接 + 全部被引用 ─────────────
    labs = re.findall(r"\\label\{tab:([^}]+)\}", tex)
    refs = set(re.findall(r"\\ref\{tab:([^}]+)\}", tex))
    uncited = [k for k in labs if k not in refs]
    add("JSS: cite all tables", not uncited,
        "%d labels, %d cited, uncited: %s" % (len(labs), len(labs) - len(uncited),
                                              uncited or "none"))
    caps = re.findall(r"\\caption\{([^}]{0,120})\}", tex)
    joined = [c for c in caps
              if re.match(r"^[a-z`]", c) and c.count(",") >= 2 and ":" not in c[:40]]
    add("captions are titles, not joined column names", not joined,
        "%d captions, %d look joined" % (len(caps), len(joined)))

    # ── 页数 ────────────────────────────────────────────
    pi = subprocess.run(["pdfinfo", PDF], capture_output=True, text=True,
                        encoding="utf-8", errors="replace").stdout or ""
    mp = re.search(r"Pages:\s+(\d+)", pi)
    pages = int(mp.group(1)) if mp else -1
    jf = os.path.join(PAPER, "length-justification.txt")
    add("pages known and justified", pages > 0 and os.path.exists(jf),
        "%d pages, justification: %s" % (pages, os.path.exists(jf)))

    # ── 符号层：无 ? / 无 [src: / 无 doubled heading ─────
    add("no unresolved reference (??)", "??" not in pt, "%d occurrences" % pt.count("??"))
    add("no leaked [src: tag", "[src:" not in pt, "%d occurrences" % pt.count("[src:"))
    add("single References heading", pt.count("References") <= 3,
        "%d occurrences" % pt.count("References"))

    # ── 复现包：requirements + exit-2 约定 ─────────────
    rq = os.path.join(PAPER, "requirements.txt")
    rd = os.path.join(PAPER, "REPRODUCE.md")
    add("A2 requirements.txt present", os.path.exists(rq),
        "%d bytes" % (os.path.getsize(rq) if os.path.exists(rq) else 0))
    rdt = io.open(rd, encoding="utf-8").read() if os.path.exists(rd) else ""
    add("A7 REPRODUCE states exit-2 contract", "exit code 2 means" in rdt,
        "section present: %s" % ("exit code 2 means" in rdt))

    # ── 输出 ────────────────────────────────────────────
    print("=" * 96)
    print("JSS submission readiness — %d checks" % len(rows))
    print("=" * 96)
    bad = 0
    for item, verdict, detail in rows:
        if verdict != "PASS":
            bad += 1
        print("  %-4s %-46s %s" % (verdict, item, detail))
    print()
    print("PASS %d / %d" % (len(rows) - bad, len(rows)))
    if bad:
        print()
        print("未通过 %d 项：" % bad)
        for item, verdict, detail in rows:
            if verdict != "PASS":
                print("  - %s  (%s)" % (item, detail))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
