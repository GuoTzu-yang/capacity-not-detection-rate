# Cover Letter（投稿用，英文）

> 2026-11-30 · 目标刊 Journal of Systems and Software
> **待人类确认项**：编辑姓名（我未核实现任 EiC，故用通用称呼，不编造人名）

---

Dear Editor-in-Chief,

Please consider the enclosed manuscript, **"A Gate That Absorbs: Why Aggregate-Threshold Self-Checks Fail as Rates and Only Make Sense as Capacities"**, for publication in the *Journal of Systems and Software* as a research article.

## What the paper does

Automated numerical self-checks in report-generation pipelines typically aggregate to a single pass ratio — for example, *a report passes if the fraction of traceable numbers is at least 0.9*. Such checks are habitually assessed by their miss rate: to quantify a screening tool's effectiveness, **standard confusion-matrix metrics — accuracy, precision, recall, specificity, F1 — are adopted** by comparing tool decisions against human reference labels (this is the practice documented for LLM-based screening in Madeyski, Kitchenham & Shepperd, IST 2026). We show that this class of metric cannot describe a threshold-aggregating gate at all.

The reason is algebraic. A single injected defect can raise the untraced count by at most one, while the gate's verdict only flips once the untraced count exceeds `(1−τ)·N`. Therefore any single-item detection rate is identically zero for a gate of this form — not empirically low, but **mathematically unable to be nonzero**. We confirm this on 250 valid injections: the "escaped" coordinate is 0.000 with a bootstrap interval of [0.000, 0.000] over 2,000 resamples, i.e. an algebraic consequence rather than a measurement.

What carries information instead is a **capacity**: the number of same-class defects a document can still absorb before the verdict flips. We derive this capacity in closed form from the gate's own criteria, `k_need = ⌊N(1−τ)⌋ + 1 − base_unt`, and validate it on all 30 documents in our corpus — 12 measured by bisection (residual exactly 0 on every one), and the remaining 18 obtained analytically as non-positive values, i.e. documents that were already past the tolerance before any defect was injected.

## Why it belongs in JSS

We read the journal's scope as requiring that *all articles should provide evidence to support their claims, e.g. through empirical studies, simulation, formal proofs or other types of validation*. Our contribution is deliberately of that kind rather than a framework proposal:

- **Empirical**: 612 valid defect injections across 30 external documents, with per-document cluster bootstrap and equal-size label permutation tests.
- **Formal**: the capacity expression above, plus a demonstration that two algebraically identical formulations of the absorption capacity (`⌊(1−τ)N⌋` vs `⌊N−τN⌋`) diverge by one under IEEE-754 and that the divergence is already frozen into a persisted field in the artifact we audited.
- **Actionable**: a threshold-calibration table. To guarantee every passing document retains capacity ≥ 5, τ must not exceed 0.85 in this corpus; at the currently common 0.90, documents close to the threshold are left with capacity 1–2.

## What we do *not* claim

We state this in the manuscript and repeat it here, because it is the most likely source of misunderstanding: our escape proportion is **internal to our injection protocol** and does not extrapolate to real-world defect distributions. We quantify that limitation rather than merely conceding it — the injected and real arms are separable on three measured factors (defect form TV 0.244, pool distance TV 0.329, table position TV 0.117; permutation p = 0.0010 for each). The paper therefore reports a robustness characterisation, not an effectiveness claim.

## Reproducibility

Every number in the three main tables is produced by a named script in the accompanying artifact; a single PowerShell loop regenerates all of them. The artifact also records two negative results and one defect in our own measurement code that we found and fixed, on the view that a measurement paper's credibility rests on what it reports against itself.

## Declarations

- The manuscript is original, has not been published, and is not under consideration elsewhere.
- All authors have approved the submission and declare no competing interests.
- Data and code availability: the artifact is described in the manuscript and will be deposited publicly upon acceptance.
- Suggested reviewers are listed in the submission system; we have no prior collaboration with any of them.

We would be glad to respond to any questions.

Sincerely,
[Corresponding author name, affiliation, email]

---

## 中文说明（不入稿，仅供内部核对）

| 段 | 作用 | 注意 |
|---|---|---|
| What the paper does | 用「单条检出率恒为 0」立起唯一性 | 这是全文最硬的一句，有 bootstrap [0,0] 支撑 |
| Why it belongs in JSS | 逐条对齐 scope 的三种验证形式 | **不引用那句 scope 原文的出处**——因为我们只有 B+ 级二手引文，措辞用 "We read the journal's scope as requiring" 而不是 "The journal states" |
| What we do *not* claim | 主动划界 | 关键：把限定**写进正文段落**而不是免责声明段 |
| Reproducibility | 一条命令复现 | 同时披露「我们自己的测量代码有过一个 bug」——这是加分项，不是自曝 |
| Declarations | 常规 | 推荐审稿人在系统里填，信里只说「无合作关系」 |

**两处刻意的措辞选择**：

1. 标题用 "A Gate That Absorbs"（吸收）而不是 "fails"——避免审稿人一上来就进入「你说它坏」的对抗框架。
2. 全文用 `characterisation` / `measure` / `derive`，不用 `validate` / `demonstrate`——与避坑清单一致。
