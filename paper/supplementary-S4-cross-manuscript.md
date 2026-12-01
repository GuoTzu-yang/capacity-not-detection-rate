# Supplementary material · S4  Cross-manuscript summary

> Referenced from §5. **This is a listing, not a finding**, which is why it moved: a table of three manuscripts' rates answers no question that the surrounding text does not, and §5.6 already states the one thing that mattered — that *not recorded* differs from zero.

## S4.1 The table

| manuscript | criterion-level / manuscript-level checks | manuscript-level tiers (n=8) | position-resolvable (J8 pool) | numeric tracing (verify pool) | years unclassified (old convention) |
|---|---|---|---|---|---|
| **A** | 7 / 8 | 8 / 0 / 0 | **932/953** | **367/370** | 0 |
| **B** | not recorded | not recorded | not recorded | **398/398** | 4 |
| **C** | not recorded | not recorded | not recorded | **402/402** | 14 |

**The two rate columns are different pools and cannot be added.** Position-resolvability was computed only for A (J8's pool is `results/`); numeric tracing is `verify.py`'s pool (which includes the frozen table) and was computed for all three.

**B and C were not graded item by item, so those cells say "not recorded" rather than being filled in.**

> **A note on this table's provenance, revised.** An earlier version of this paper said these six values came only from the audited system's written documentation and could not be recomputed. **That is no longer accurate.** The three manuscripts' sources are present in the repository, and the system's own `verify.py` reproduces all three figures exactly:
>
> ```
> python verify.py out/kzs2026/A/paper.tex --json   ->  370 numbers, 3 untraced  =  367/370
> python verify.py out/kzs2026/B/paper.tex --json   ->  398 numbers, 0 untraced  =  398/398
> python verify.py out/kzs2026/C/paper.tex --json   ->  402 numbers, 0 untraced  =  402/402
> ```
>
> **Re-run log**: `04-证据/主结果/cross_manuscript_verify.json`, script `02-方法/可重跑/cross_manuscript_verify.py`. **The `not recorded` cells remain unrecorded** — those grades were never done, and re-running `verify.py` does not produce them.

 *Not recorded* means **the check was not run** — it does not mean it ran and returned zero. **Keeping those two apart matters, because writing an unperformed check as 0 tells a reader it was performed and found nothing.**

