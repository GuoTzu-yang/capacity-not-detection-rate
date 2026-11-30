# Supplementary material · S2  The audited system's own threat list, and what stays open

> Referenced from §11.3. **This is the audited system's self-assessment, not this paper's contribution.** It is placed here so that a reader can check the boundary claims without inflating the body with material that does not carry the argument.

## S2.1 The project's own threat list, and which ones this paper moved

The project's Q2 planning document lists ten threats. Three of them are directly affected by this paper.

| # | threat | status after this paper |
|---|---|---|
| 1 | the classifier is a shape rule (**unquantified, largest residual risk**) | **still open** — §7 shows a shape rule misfiring on legal LaTeX, which is one instance, not a rate |
| 2 | single corpus: 23 problems, all mathematical modelling | **partially addressed** — 34 external papers added, but only for text-only criteria (§7) |
| 3 | A/B with n = 1 | unchanged — this paper reports no A/B |
| 4 | both arms share a base model (Knight–Leveson 1986) | unchanged |
| 5 | L3 cannot catch a fabricated iteration history | unchanged — J8 binds values to scripts, not histories |
| **6** | **of 35 checks, only 6 validated by constructed defects** | **moved: 15 of 35** (§§ 判据覆盖清单). Still below the project's own threshold of 8 for a *different* purpose, and far from 35 |
| 7 | the A/B is a snapshot | unchanged |
| **8** | **self-produced corpus is circular: written by this architecture, checked by this architecture** | **partially broken** — the 34 external papers were not produced by this pipeline; but they are academic papers, not industrial reports (§7.5) |
| 9 | "30 seconds per manual check" is an estimate | unchanged [未] |
| 10 | ablation covered 5 problems, not 23 | unchanged |

**Two of ten moved, one partially.** We state this rather than claiming the list is "addressed".

## S2.2 What stays open, stated as open

| item | why it stays open |
|---|---|
| The true defect rate against real (not injected) defects | requires an industrial corpus with ground truth; **we have none** |
| Whether a second implementation would reproduce the coordinates | requires a second implementation; **we have not found one** |
| The magnitude of the injection-to-reality bias | TV is measured, the behavioural consequence is not |
| The 34-vs-30 discrepancy in corpus size | **not investigated** |
| Whether the merging step in §7 distorts any judgement | **not validated against a hand-checked paper** |
| The rate of detector error (class 10.3) | the measuring instrument is the suspect |

**We list these here rather than in a footnote because the paper's claim is precisely that boundaries should be stated, not discovered by a reviewer.**

---



---

## S2.3 Which of them this paper moved

Three of the ten are directly affected by this paper:

| # | threat | status after this paper |
|---|---|---|
| 1 | the classifier is a shape rule (**unquantified; largest residual risk**) | **still open** — §7 shows one instance of a shape rule misfiring, not a rate |
| 2 | single corpus | **partially addressed** — 34 external papers added, but only for text-only criteria |
| **6** | **of 35 checks, only 6 validated by constructed defects** | **moved: 9 are now independently shown mutation-sensitive** (§11.5) |
| **8** | **self-produced corpus is circular** | **partially broken** — the 34 papers were not produced by this pipeline |

**Two of ten moved, one partially.** We state this rather than claiming the list is "addressed".
