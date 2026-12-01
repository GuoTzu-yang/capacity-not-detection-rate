#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""export_for_release.py — 从中文开发树生成英文发布树。

为什么要有这一步：
    论文里写的命令是 `python scripts/final_check.py`，而本地开发树的目录是
    `02-方法/可重跑/final_check.py`。**两者必须对得上，否则评委照抄命令会失败。**

    标准做法：**发布树和开发树分开**。开发树保持中文（不动项目），
    发布树用英文目录，README 在根。GitHub 的 `main` 放发布树。

映射：
    scripts/   <- 02-方法/可重跑
    evidence/  <- 04-证据/主结果
    paper/     <- 05-文档/投稿包
    spec/      <- 01-规格
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import os
import shutil
import sys
import tempfile

ARCH = _root()
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(tempfile.gettempdir(), "release")

# (源, 目标, 是否收)
PLAN = [
    (r"01-规格", "spec", True),
    (r"02-方法\可重跑", "scripts", True),
    (r"04-证据\主结果", "evidence", True),
    # 被审计系统的产物快照：claim_audit 的 14 条 [主文] 断言靠它，
    # 否则干净机器上会退回 188/197。这些是产物不是系统，见其 README。
    (r"04-证据\auditee-artifacts", "evidence/auditee-artifacts", True),
    (r"05-文档\投稿包", "paper", True),
    (r"05-文档\论文", "paper-source", True),   # claim_audit.py 在这里
]

# 不收
IGNORE = shutil.ignore_patterns(
    "_replication", "_compile_*.log", "*.aux", "*.out", "*.spl", "*.log",
    "__pycache__", "*.pyc", "pages", "pages_all", "sheet_*.png",
    "_*.png",
    "*.zip", "_old", "_backup_before_*", "_08-*",
)

README = """# Capacity, Not Detection Rate

**What an aggregate audit gate actually measures.**

Paper + replication package. Submitted to the *Journal of Systems and Software*.

---

## The claim

A gate that decides a document by comparing an **aggregate ratio against a threshold**
cannot be moved by a **single defect**, once its headroom exceeds one item. The
per-item detection rate at the decision boundary is **identically zero** — not small,
zero. This is derived (§8), measured on 12 documents × 250 injections (§9), and
confirmed against two gates on the same corpus.

**Report capacity, not detection rate.**

---

## Reproduce in three steps

### 1. Get the code

```bash
git clone https://github.com/GuoTzu-yang/capacity-not-detection-rate.git
cd capacity-not-detection-rate
```

### 2. Run the whole chain

```bash
python scripts/final_check.py
```

Python 3.11+. The core chain uses the standard library only.

It runs **twelve scripts**, then the paper's numbered assertions, and prints one line
per script with its exit code. **It exits 0 only if every script exits 0 and every
assertion passes.**

Expected last lines:

```
claim_audit.py                 0         0.1s  t<...>191<...>
<...> 7 <...>, 0 <...>
```

### 3. Check any number against its source

Every quantity in the manuscript resolves to a field in `evidence/`. The mapping is
`paper/supplementary-S7-source-index.md`; the checker is `paper-source/claim_audit.py`.

```bash
python paper-source/claim_audit.py
```

---

## What is where

| directory | contents |
|---|---|
| `paper/` | the manuscript (`paper.tex`, `paper.pdf`), seven figures at 300 dpi, highlights, length justification, Supplementary S1-S7 |
| `paper-source/` | the markdown section files the manuscript is built from, plus `claim_audit.py` and the build scripts |
| `scripts/` | 47 scripts: the twelve-script check chain (`claim_audit.py` lives in `paper-source/`), thirteen robustness tests, and the converters and generators |
| `evidence/` | every evidence JSON. Every reported number carries a pointer into this directory |
| `spec/` | the specification the criteria were written against |

---

## Build the paper from source

```bash
python scripts/merge_paper.py                                    # sections -> one markdown
python scripts/md2tex.py <merged.md> paper/paper.tex             # markdown -> LaTeX
python scripts/make_figs.py && python scripts/make_figs2.py      # seven figures, PNG + PDF
python scripts/tex_compile.py                                    # xelatex twice, then pdflatex
```

**`tex_compile.py` runs `xelatex` twice on purpose:** `\\cite` with `thebibliography`
needs the first pass to write `.aux` and the second to resolve it. One pass produces
`[? ]` throughout.

---

## The robustness tests

Eleven scripts, separate from the main chain. Run them all:

```bash
python scripts/selftest_all.py
```

| script | what it breaks | verdict |
|---|---|---|
| `robustness_r1.py` | re-runs the chain twice and diffs SHA-256 | 72 of 72 artefacts byte-identical |
| `robustness_r2.py` | structural destruction of an evidence file | 0 of 4 silent |
| `robustness_r2b.py` | semantic destruction (type, trailing space, rename, empty) | 0 of 5 silent |
| `robustness_r2c.py` | link-level destruction (corpus missing, all tex deleted) | 2 of 3 silent, both fixed |
| `robustness_r2d.py` | input missing for the three P1 scripts | 0 of 2 silent |
| `robustness_r3.py` | empty file, BOM, GBK bytes, JSON array, HTML, null | 0 of 6 silent |
| `robustness_r4.py` | four different working directories | artefacts identical 5 of 5 |
| `robustness_r5.py` | two processes on one output; kill mid-run | 20 of 20 clean; atomic write |
| `robustness_r6.py` | `None`, self-contradiction, negative, >1, 10^9, negative N | 5 of 6 loud, the sixth fixed |
| `robustness_r6b.py` | empty set, single element, empty dict | 2 of 3 silent, both fixed |
| `robustness_r7.py` | delete an evidence file / the whole corpus | 3 of 3 loud |
| `robustness_r8.py` | seeds, clock, unordered directory walk | no random source; all walks sorted |
| `robustness_r9.py` | long paths, read-only target, concurrent writes, SIGKILL | see output |

---

## What this package does not contain, and why

**The 34-paper external corpus is not redistributed.** Those are third-party arXiv
preprints. Every paper is identified:

```
evidence/external_corpus_judge.json -> per_paper[].paper   (34 arXiv IDs)
evidence/kneed_all30.json           -> rows[].paper        (the 30-document subset)
```

Fetch them by ID and place each under a directory of its choosing; the judge reads any
`.tex` tree.

**Two artefacts cannot be regenerated by any script here**, and the paper says so where
it uses them: `kneed_all30.json` and `recalc_with_null.json` are one-off products of
the original archival analysis.

**Evidence files carry absolute paths from the machine that produced them.** Fields
such as `corpus`, `frozen`, `resdir`, `json_path` and `last` record where a run happened
and what the audited system printed at the time. They are part of the evidence rather
than configuration: no script here reads them to decide where to look, and no reported
number depends on them. They are left untouched because editing them would turn a
record of what happened into a cleaned-up version of it.

**Four of the scripts need the audited system itself**, and they take its location from
`AUDITEE_ROOT`. Without that variable they fall back to the path where the analysis was
done, which will not exist on another machine. What happens then is a **loud failure,
not a silent skip**: `outcome_family_inject.py` prints `MISSING: <path>` and exits 2,
`cross_manuscript_verify.py` and `semantic_defect_probe.py` exit non-zero, and only
`gate_samples.py` prints `SKIP` and exits 2 by design. That asymmetry is intentional —
those three compute numbers this paper reports, so a missing input must stop the chain
rather than quietly remove a row from it. The four are `outcome_family_inject.py`,
`cross_manuscript_verify.py`, `semantic_defect_probe.py` and `gate_samples.py`; the
other five never touch the audited system.

---

## Known limits, stated rather than hidden

| limit | evidence |
|---|---|
| the audit verifies **internal consistency** (manuscript vs JSON), not external validity (JSON vs corpus) | removing the whole corpus still leaves every assertion passing — we ran that experiment |
| the merge step is not validated at scale | one paper checked by hand against its flattened form |
| **7 of 34** external papers have unresolved `\\input` | `evidence/external_corpus_judge.json -> unresolved_papers` |
| human-effort figures are our readings, nobody has timed them | flagged in the manuscript |
| cross-filesystem `os.walk` order, true power loss, disk full | not tested |

---

## License and contact

Code: MIT. Text and figures: CC BY 4.0.

**GuoTzu-yang** — 2124675822@qq.com
"""


def main():
    if os.path.exists(OUT):
        # git 的对象文件是只读的，plain rmtree 会 PermissionError。
        # onerror 回调先把只读位清掉再删。
        import stat as _stat
        def _force(func, path, _exc):
            try:
                os.chmod(path, _stat.S_IWRITE)
                func(path)
            except Exception:
                pass
        shutil.rmtree(OUT, onerror=_force)
    os.makedirs(OUT)

    n = 0
    for src_rel, dst_rel, take in PLAN:
        src = os.path.join(ARCH, src_rel.replace("\\", os.sep))
        if not os.path.exists(src):
            print("  **missing** %s" % src_rel)
            continue
        dst = os.path.join(OUT, dst_rel)
        if os.path.isdir(src):
            shutil.copytree(src, dst, ignore=IGNORE)
            c = sum(len(fs) for _r, _d, fs in os.walk(dst))
        else:
            shutil.copy2(src, dst)
            c = 1
        n += c
        print("  %-22s <- %-20s %4d files" % (dst_rel + "/", src_rel, c))

    io.open(os.path.join(OUT, "README.md"), "w", encoding="utf-8",
            newline="\n").write(README)
    print("  README.md written")

    # 顶层也要有「怎么跑」：README 说这是什么，REPRODUCE 说怎么验。
    # 评委第一个找的是后者，埋在 paper/ 里等于没有。
    for _name in ("REPRODUCE.md", "requirements.txt"):
        _src = os.path.join(ARCH, "05-文档", "投稿包", _name)
        if os.path.exists(_src):
            shutil.copy2(_src, os.path.join(OUT, _name))
            print("  %s copied to top level" % _name)
        else:
            print("  **missing** 05-文档/投稿包/%s" % _name)

    # 顶层还缺 .gitignore
    gi = """# build artefacts
paper/*.aux
paper/*.out
paper/*.spl
paper/*.log
__pycache__/
*.pyc
*.zip
paper/pages/
paper/pages_all/
paper/sheet_*.png
"""
    io.open(os.path.join(OUT, ".gitignore"), "w", encoding="utf-8",
            newline="\n").write(gi)

    print()
    print("release tree: %s  (%d files)" % (OUT, n))


if __name__ == "__main__":
    main()
