# Supplementary S7 - Source index

Every quantity in the manuscript resolves to a field in a machine-readable
artefact. This table is that mapping in full: the middle column names what the
manuscript reports, the right column names the artefact it came from.

**Why this is a supplement rather than inline.** An earlier draft carried the
path after every number. That is accurate but unreadable: a reader following the
argument does not want an internal path in the middle of a sentence. Moving the
mapping here keeps the traceability and loses the clutter.

**How to check it.** All artefacts live under `the evidence/ directory` in the
replication package. `claim_audit.py` recomputes the paper's assertions by reading
these artefacts and comparing each value against the number printed in the
manuscript; it exits 0 only when every one agrees.

```
python scripts/final_check.py
```

| # | what the manuscript reports | artefact |
|---|---|---|
| 1 | , not seven  The system ships **eight** criteria, each an independent script with constructed samples and mutations | ``平台/证明/J1–J8.json`` |
| 2 | json`]: 7 + 7 + 5 + 9 + 5 + 5 + 5 + 8 = 51 mutations, **60 constructed samples**, **zero fake tests** | ``claim_audit.py` 的 `[主文` |
| 3 | e table level to the item level, the criterion operates and resolves 932 of 932 computed entries with zero untraced | ``outcome_family_inject.json` → `J8.baseline`` |
| 4 | We ran twelve text-only criteria over **34 external arXiv papers** | ``external_corpus_judge.json`` |
| 5 |  tracing / **per-item binding** (script hash + output hash + position) / **932/932 traced** / **100%** (98 of 98) / | ``recalc_with_null.json` · `outcome_family_inject.json`` |
| 6 |  annotation, with the project's own verdict flipping from "base rate not trustworthy" to "trustworthy" between them | ``kappa_v3_final.json` → `kappa_history`` |
| 7 | 8%) | `项目主文 §5` |
| 8 | **We constructed exactly that, in four heterogeneous variants** | ``semantic_defect_probe.json`` |
| 9 | We verified this on all 30 documents | ``kneed_all30.json`` |
| 10 | ### Three classes are already known, and all three are repairable  The system reports three failures against itself | `项目主文 §7` |
| 11 | 000]** | ``coordinates_612.json`` |
| 12 | json` records a correction | ``kappa_history` / `correction`` |

**12 distinct artefacts** back the numbers in the manuscript.

---

## What a pointer is not

A pointer says *this number came from that field*. It does **not** say the field
is a faithful record of the corpus. The manuscript separates the two (Section 10):

| the pointer shows | the pointer does not show |
|---|---|
| the number was read from this artefact | the artefact records the corpus without bias |
| reading it again gives the same value | the reading is the right reading |
| an assertion covers it | the assertion is the right assertion |

We ran the experiment that separates them (Section 10.2): removing the entire
external corpus leaves every assertion passing, because the assertions read
artefacts and not sources. That is the boundary this paper draws, stated rather
than hidden.
