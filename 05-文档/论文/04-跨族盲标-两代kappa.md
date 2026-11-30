# 合并稿 · §6 跨族盲标：同一个 κ 的两个值

> 2026-11-30 起草 · 判据 ⑤ · **本节取代主文 §6**
> 每个数字后标 `[文 xxx]`；全部在 `claim_audit.py` 的 197 条里可核。

---

## Who caught it: one κ, two protocols, opposite verdicts

### The column and why it needed a second judge

Every ledger entry records who caught the defect: a machine criterion, an experiment, or a human reading. Originally the author was the only labeller. To get a second judge, another model family was asked to label the same entries blind — shown only an index and a description of the phenomenon, with the label field removed at the code level.

The result is usually reported as one number. **We report two, because the project's own artifacts contain two.**

### Two protocols, two κ, two verdicts

The two values are set side by side in [tab:kappa].

<!-- tab:kappa -->
<!-- caption: Two kappa protocols over the same artefacts, and their opposite verdicts -->
| artifact | n | agree | p_o | p_e | **κ** | its own verdict |
|---|---|---|---|---|---|---|
| `R07_intercoder_kappa/coder2_kappa.json` | 19 | — | 0.4737 | 0.3213 | **0.2245** | **"slight agreement ⇒ base rate not trustworthy"** |
| `R08_predicates_and_kappa/kappa_v3_final.json` | **27** | **22** | 0.8148 | 0.4705 | **0.6503** | **"substantial agreement ⇒ base rate citable"** |

[文 `out/archive/rounds/R08_predicates_and_kappa/results/kappa_v3_final.json`]

The same artifact records the history explicitly:

```json
"kappa_history": {"v1_adjectives": 0.224, "v3_predicates": 0.6503}
```

- **v1 = adjective-level annotation**: the judge says whether the evidence in a sentence is L1 / L2 / L3, described adjectivally.
- **v3 = predicate-level annotation**: the same judgement rewritten as a decidable predicate.

**Between these two artifacts three things changed at once**, and we must be explicit about that rather than attributing the shift to "the protocol" as a single variable:

Three things changed between the two protocols. **Unit granularity** moved from adjective level to predicate level; **the sample** from n = 19 to n = 27; and **the marginal distribution** `p_e` from 0.3213 to 0.4705.

We cannot decompose the shift into these three components from the artifacts we have [未]. What we can say is narrower and still worth saying: κ moved from 0.2245 to 0.6503 across a change that altered all three, and the project's own recorded verdict moved with it. A reader who wants the mechanism, *which* of the three features did the work,  will not find it here, and we say so instead of implying that "the protocol" is one variable.

### Why we report both

Reporting only 0.2245 would tell a reader that cross-family agreement is very low, and would hide that a different specification reaches 0.65. Reporting only 0.6503 would tell a reader that agreement is high, and would hide that the original specification reaches 0.22.

Reporting both lets the reader see the thing that matters more:

> κ is set by the annotation protocol, not by how similar two models are.

0.2245 and 0.6503 are both arithmetically correct and both internally consistent. Neither is the value of cross-family agreement; but we state this precisely rather than rhetorically:

> Cross-family agreement **does exist** as a quantity; it is the agreement rate between two families **under a fixed instrument**. What does not exist is an instrument-invariant value. So the correct word is **not identified**, not **nonexistent**: *cross-family agreement is not identified until the instrument is fixed.*

Fixing the instrument is therefore a choice we have to make and defend, and the defence must not be the κ value itself; that would be circular. We adopt **v3 (predicate-level) as the specification of record**, on **construct-validity** grounds that are independent of κ:

> **The downstream measurement is mechanical, and it operates on predicates.** Every criterion in §3 compares a declared `kind`, a declared source field, or a value at a resolvable position — all decidable predicates. An adjective-level unit is not decidable by that machinery at all. v3 uses the same unit the downstream measurement uses; v1 does not.

Under that choice, the base rate is citable **only under v3**, and v1 is reported as protocol sensitivity, not as an alternative truth. A reader who prefers v1's unit is not free to read our base rate; they are free to re-annotate at v3 and recompute, which is the point of reporting both.

This is the same claim the paper makes about gates, applied to its own validation statistic: a criterion certifies internal consistency within a stipulated scope; it does not certify that the scope is the right one.

**But an audit paper cannot stop at that observation.** If every verdict is protocol-relative, then declaring both verdicts "not the truth" while displaying them side by side would leave the audit with no output: an auditor who refuses every ruling has produced nothing. That is why §6.3 above does not end with "both are protocol-relative" but with a defended choice of record, made on grounds independent of the statistic it licenses.

### The 57-entry figure in the main report, and how it relates

The **audited system's own documentation** reports 34 of 57 agreeing, `p_o = 34/57 ≈ 0.5965`, `p_e = 0.4786`, κ ≈ 0.2261 [文 主文 §6].

**We verified that arithmetic**: it is self-consistent, and `attribution-stats.json` records `labeled: 57` [文 `attribution-stats.json`]. **That figure is the v1 protocol**, and it is the more conservative of the two.

We report the v1 arithmetic as the project reports it, and the v3 artifact as the project's own later revision. **We do not choose between them.** A reader who takes one number must take the protocol that produced it.

The project's uncertainty treatment of the v1 estimate is worth recording: a label-permutation test (20 000 shuffles, each side keeping its marginals) gives one-sided **p = 0.0119**, while Cohen's simple-variance Wald interval is **[−0.0182, 0.4704]**, crossing zero. **The two disagree, and the project takes the permutation result** on the ground that Wald treats agreement as binomial and is unreliable far from κ = 0.5. We agree with that reasoning and reproduce it rather than smoothing it.

### What this κ does not establish

**The second judge is a model, not a person.** It read a description the author had already distilled. The κ therefore measures reproducibility of *this labelling protocol under this instrument*, not inter-human agreement.

**Low agreement does not imply the column is un-mechanisable.** It may come from category definitions, from the prompt, or from the second judge's bias. Distinguishing those requires multiple human judges under a fixed protocol; **the project did not do that, and neither do we** [未].

**A second trial made the instrument question sharper.** Two model families were asked to judge the same set of review comments as accept-or-reject. The first result was unusable: one family, run ten times on identical input, produced stability 0/3 with four to ten distinct reasons per item — and setting temperature to 0 did not fix it. The other family was stable 3/3 but **stably wrong on one item**.

### The one item both families agreed on

The single item where the two families agreed was the item both got wrong.

This is [Knight1986]'s common-cause failure appearing on two models: they share the criterion "does this sentence read like a rigorous paper", so they pass the same untruthful claim together.

And the two families are not two readings of one ruler; they are two rulers biased in opposite directions. Split the same comments by human adjudication: on the half a human would reject, one family let 2 of 9 through and the other let 2 of 13 through; on the half a human would accept, one family rejected none of 3 while the other rejected 8 of 9.

So one family leans "accept" and the other leans "reject". "Switching family will be more accurate" does not hold — switching family switches the kind of error. Voting does cancel this kind of opposed bias, but the result lands in the middle, which fixes neither the over-acceptance nor the over-rejection. What is fatal is the same-direction error, which is exactly the one item above.

We therefore treat multi-model voting as a sieve, not as evidence.

---

## 数字溯源表

| 数字 | 出处 | 状态 |
|---|---|---|
| κ 0.2245（n=19, p_o 0.4737, p_e 0.3213） | `R07_intercoder_kappa/coder2_kappa.json` | [实] 直读 |
| κ 0.6503（n=27, agree 22, p_o 0.8148, p_e 0.4705） | `R08_predicates_and_kappa/kappa_v3_final.json` | [实] 直读 |
| `kappa_history` v1 0.224 / v3 0.6503 | 同上 | [实] |
| 34/57, p_o 0.5965, p_e 0.4786, κ 0.2261 | 主文 §6 | [实] 直读 + 算术复算 |
| `labeled: 57` | `attribution-stats.json` | [实] |
| p = 0.0119（20000 次置换）、Wald [−0.0182, 0.4704] | 主文 §6 | [实] 直读 |
| 10 次运行稳定度 0/3；另一族 3/3 且 1 条稳定错 | 主文 §6 | [实] 直读 |
| 2/9、2/13、0/3、8/9 | 主文 §6 | [实] 直读 |
| 第 12 句原判 NOISE（脚本截断）、已重判 L3 | `kappa_v3_final.json` → `correction` | [实] |
