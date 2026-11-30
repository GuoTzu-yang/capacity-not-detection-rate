#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_replication_package.py — 生成 JSS 的 replication package。

为什么需要它：
    DeepSeek 的评审意见里最刺的一条：
    「一篇核心论点是『测量』的论文，如果无法让审稿人验证其测量过程本身，
      会是一个硬伤。」
    这个项目本来就有完整的可重跑链（7 个 final_check + 11 个 robustness
    + 191 条核），但从没打成一个包交出去 —— 有这个能力，没有交这个证据。

收什么：
    01-规格          规格文件
    02-方法/可重跑    37 个脚本（含 191 条核、11 个健壮性测试）
    04-证据/主结果    所有证据 JSON（数字的落点）
    05-文档/投稿包    论文源、图、length justification
    00-读我/研讨      与内部评审的对抗记录（可选，但它是「怎么做出来的」的证据）

不收什么，以及为什么：
    03-样本/外部语料  34 篇 arXiv 论文，第三方版权，约 10 MB
                      → 改成「如何获取」清单（arXiv ID 全在 kneed_all30.json 里）
    99-元            本次会话的临时文件
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import json
import os
import shutil
import sys
import zipfile

ARCH = _root()
OUT = _dir_of('paper')
# TEMP-STAGE：staging 必须放在被复制树的**外面**。
#   第一版写成 OUT/_replication，而 OUT 本身就在 PLAN 里要复制，
#   于是 copytree 把自己复制进自己 → 无限嵌套 → WinError 206（路径太长）。
STAGE = os.path.join(os.environ.get("TEMP", r"C:\Windows\Temp"),
                     "_repl_stage")
ZIP = os.path.join(OUT, "replication-package.zip")

# (相对路径, 收不收, 说明)
PLAN = [
    ("01-规格", True),
    ("02-方法/可重跑", True),
    # claim_audit.py 在 05-文档/论文/，不在 02-方法/可重跑/ ——
    # 第一版漏了它，而 README 说「191 条断言」正是它跑的。
    # 一个「复现包」缺了跑断言的那个脚本，等于没复现。
    (r"05-文档\论文", True),
    (r"04-证据\主结果", True),
    (r"05-文档\投稿包", True),
    # PURE-PACKAGE：`00-读我/研讨` **不打进包**。
    #   那里是和内部评审的对话记录（26 个 .log + 96 个 .md），
    #   属于内部工作过程，不是研究者需要的东西。
    #   一句话：**包里只放「能跑的东西」和「数字的落点」，不放「我是怎么想出来的」。**
]

README = """# Replication package

**Paper**: *Capacity, Not Detection Rate: What an Aggregate Audit Gate Actually Measures*

This package contains everything needed to re-run the measurements reported in the
paper, and the artefacts every reported number resolves to.

---

## 1 One command

```
python 02-方法/可重跑/final_check.py
```

It runs seven scripts, then **191 numbered assertions**, printing one line per script
with its exit code. **It exits 0 only if every script exits 0 and every assertion passes.**

Expected output (last three lines):

```
claim_audit.py                 0         0.1s  检查 191 条 · 通过 191 · 失败 0

总计 7 个脚本，非零退出 0 个
```

**Requirements**: Python 3.11+ (standard library only for the core chain).
The paper build additionally needs a TeX distribution with `xelatex` and `xeCJK`.

---

## 2 What each directory is

| directory | contents |
|---|---|
| `01-规格/` | the specification files the criteria were written against |
| `02-方法/可重跑/` | **37 scripts** — the seven the paper's numbers come from, the eleven robustness tests, and the converters (markdown → LaTeX, figure generation) |
| `04-证据/主结果/` | **every evidence JSON** — each number in the manuscript carries an inline `[src: file → field]` pointer into this directory |
| `05-文档/投稿包/` | paper source, three figures (PNG + PDF, 300 dpi), length justification |

---

## 3 The robustness tests (eleven scripts, separate from the main chain)

| script | what it breaks | verdict reported in the paper |
|---|---|---|
| `robustness_r1.py` | re-runs the whole chain twice and diffs SHA-256 | 72 of 72 artefacts byte-identical |
| `robustness_r2.py` | structural destruction of an evidence file | 0 of 4 silent |
| `robustness_r2b.py` | semantic destruction (type, trailing space, rename, empty) | 0 of 5 silent |
| `robustness_r2c.py` | link-level destruction (corpus missing, all tex deleted) | 2 of 3 silent → **both fixed** |
| `robustness_r2d.py` | input missing for the three P1 scripts | 0 of 2 silent |
| `robustness_r3.py` | empty file, BOM, GBK bytes, JSON array, HTML, `null` | 0 of 6 silent |
| `robustness_r4.py` | four different working directories | artefacts identical 5 of 5 |
| `robustness_r5.py` | two processes on one output; `kill` mid-run | 20 of 20 clean; atomic write |
| `robustness_r6.py` | `None`, self-contradiction, negative, >1, 10^9, negative N | 5 of 6 loud → **the sixth fixed** |
| `robustness_r6b.py` | empty set, single element, empty dict | 2 of 3 silent → **both fixed** |
| `robustness_r7.py` | delete an evidence file / the whole corpus | 3 of 3 loud |
| `robustness_r8.py` | seeds, clock, unordered directory walk | no random source; all walks sorted |
| `robustness_r9.py` | long paths, read-only target, concurrent writes, `SIGKILL` | see output |
| `selftest_all.py` | runs all of the above and prints one verdict line each | |

Run all of them:

```
python 02-方法/可重跑/selftest_all.py
```

---

## 4 What is **not** in this package, and why

**The 34-paper external corpus is not redistributed.** Those are third-party arXiv
preprints, and redistributing them is not ours to do. Every paper is identified:

```
04-证据/主结果/external_corpus_judge.json → per_paper[].paper   (34 arXiv IDs)
04-证据/主结果/kneed_all30.json            → rows[].paper        (the 30-kneed subset)
```

Fetch them by ID and place each under `03-样本/外部语料/<id>/`. The judge reads any
`.tex` tree, so the directory layout inside each paper does not need to match ours.

**Two artefacts cannot be regenerated by any script in this package**, and the paper
says so where it uses them:

- `kneed_all30.json` — one-off product of the original archival analysis. If it is
  lost, no script here recreates it. Its correctness depends on the original archive.
- `recalc_with_null.json` — same situation.

---

## 5 Known limits, stated rather than hidden

| limit | evidence |
|---|---|
| the audit verifies **internal consistency** (manuscript ↔ JSON), not external validity (JSON ↔ corpus) | removing the whole corpus still leaves 191 of 191 passing — we ran that experiment |
| the merge step is not validated at scale | one paper checked by hand against its flattened form |
| **7 of 34** external papers have unresolved `\\input` | `external_corpus_judge.json → unresolved_papers` |
| human effort figures are our readings, **nobody has timed them** | flagged `[未]` in the manuscript |
| cross-filesystem `os.walk` order, true power loss, disk full | not tested; flagged `[未]` |

---

## 6 How the paper is built

```
python 02-方法/可重跑/merge_paper.py                     # 14 section files -> 合并稿-全文.md
python 02-方法/可重跑/md2tex.py 合并稿-全文.md paper.tex  # markdown -> LaTeX
python 02-方法/可重跑/make_figs.py                       # three figures, PNG + PDF, 300 dpi
python 02-方法/可重跑/tex_compile.py                     # xelatex twice (needs .aux), then pdflatex
```

`tex_compile.py` runs `xelatex` **twice on purpose**: `\\cite` with `thebibliography`
needs the first pass to write `.aux` and the second to resolve. A single pass produces
`[? ]` throughout.
"""


def main():
    if os.path.exists(STAGE):
        shutil.rmtree(STAGE)
    os.makedirs(STAGE, exist_ok=True)

    n_files = 0
    for rel, take in PLAN:
        src = os.path.join(ARCH, rel.replace("\\", os.sep))
        if not take:
            print("  skip  %s" % rel)
            continue
        if not os.path.exists(src):
            print("  **missing** %s" % rel)
            continue
        dst = os.path.join(STAGE, rel.replace("\\", "_").replace("/", "_"))
        if os.path.isdir(src):
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns(
                "_replication", "_compile_*.log", "*.aux", "*.out", "*.spl",
                "__pycache__", "*.pyc",
                # 版面检查的中间产物：38 张 png + 4 张网格图，共约 9 MB，
                # 不是复现必需 —— 复现是「跑脚本得到图」，不是「拿走我检查过的图」。
                "pages", "pages_all", "sheet_*.png",
                # 递归 2.0：zip 本身就在 05-文档/投稿包 里，会把自己打进去。
                #   第一版漏了这条，包从 3.6 MB 涨到 15.2 MB。
                "*.zip", "_old",
                # 构建产物与备份目录，不是复现所需
                "*.log", "_backup_before_*"))
            cnt = sum(len(fs) for _r, _d, fs in os.walk(dst))
        else:
            shutil.copy2(src, dst)
            cnt = 1
        n_files += cnt
        print("  take  %-24s %4d 文件" % (rel, cnt))

    # README
    io.open(os.path.join(STAGE, "README.md"), "w", encoding="utf-8",
            newline="\n").write(README)
    print("  write README.md")

    # 打包
    if os.path.exists(ZIP):
        os.remove(ZIP)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for dp, _dn, fns in os.walk(STAGE):
            for fn in fns:
                full = os.path.join(dp, fn)
                arc = os.path.relpath(full, STAGE)
                z.write(full, arc)
    size = os.path.getsize(ZIP)
    print()
    print("  zip: %s  (%.1f MB, %d 文件)" % (ZIP, size / 1048576.0,
                                             len(zipfile.ZipFile(ZIP).namelist())))

    shutil.rmtree(STAGE)
    print("  staging 已清理")


if __name__ == "__main__":
    main()
