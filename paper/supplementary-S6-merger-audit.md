# Supplementary material · S6  An audit of the merging step, and what it costs §7

> Referenced from §7 and §11.2 boundary F. **This was the item an external reviewer named as the most likely thing to be demanded**, and the audit found a real defect — in the merging code, not in the finding.

---

## S6.1 What the merger does, and its two defects

The 34 external papers are LaTeX spanning several files. `external_corpus_judge.py` picks one main file and recursively expands `\input` / `\include`. Reading that code gives two defects, both real:

1. **`pick_main_tex` returns `cands[0]`**, where `cands` comes from `os.walk` — an order that is not defined. One paper (`2112.12870`) ships two copies of itself (root and a subdirectory), so which copy is read depends on walk order.
2. **`flatten` returns an empty string for any `\input` it cannot resolve.** No warning, no counter, no record. **A missing file becomes a missing section, silently.**

---

## S6.2 What the audit measured

An independent expander was written (`02-方法/可重跑/merge_audit2.py`) that does not import the merger, and run over all 34 papers:

| measurement | result |
|---|---|
| papers with at least one unresolved `\input` | **9 of 34** |
| of those, papers where the unresolved target is a **body section** rather than a table, figure, appendix or macro file | **8 of 34** |
| papers where the lost material is the **body prose itself** | **2 of 34** |

**The clearest case is `2611.34539`.** Its `main.tex` sits in the paper root and writes `\input{abstract}`, `\input{introduction_related}`, `\input{methods}`, `\input{results}`, `\input{discussion_conclusion}` — **eleven inputs, none of them prefixed with `drafts/`**. The files are all in `drafts/`. **The merger only tries the paper root and the main file's own directory, so all five body sections resolved to `""`.**

**That paper's `claims` verdict is FAIL and its `abstract` verdict is N/A.** The N/A is honest — the criterion found nothing to judge. **The `claims` FAIL is not: the section that would have carried a claim-versus-result discussion was deleted before the criterion ran.**

---

## S6.3 What this does to §7's numbers

§7 reports `claims` rejecting **34 of 34** and `abstract` rejecting **27 of 27 it could parse**. Those counts stand as *what the criterion returned*, and they no longer stand as *what the papers are*:

| criterion | as reported | after removing papers whose body was truncated |
|---|---|---|
| `claims` | 34 / 34 = 100% | **at least 32 / 34 = 94.1%** |
| `abstract` | 27 / 27 = 100% | **at least 26 / 27 = 96.3%** |

**Two of 34 cannot be counted either way.** `2611.34539` and `2611.34776` had body prose deleted, so their rejections are confounded with the merger — **they are neither confirmations nor counterexamples, and we do not count them as confirmations.**

**The argument does not need them.** Two criteria that reject over 94% of a corpus while containing no domain keyword are enough to show that a structural generality claim does not survive a second domain — **and 94.1% with a stated exclusion is stronger than 100% with a defect behind it.**

---

## S6.4 What was not fixed, and why

**The merger was not repaired.** Two reasons, and the second is the load-bearing one:

1. **The corpus and the judge are the project's, and the instruction under which this paper was written forbids editing project source.** The audit script is ours; the merger is not.
2. **Repairing it would change the corpus that the nine upper-bound rates in §7 were computed on**, and every one of those rates would then need re-running and re-reporting. **A repair that invalidates the numbers it is meant to make trustworthy is not obviously the right first move.** We report the defect, bound its effect, and exclude the affected papers from the counts that carry weight.

**A second implementation of the merger remains the clean fix, and we do not have one** [未].
