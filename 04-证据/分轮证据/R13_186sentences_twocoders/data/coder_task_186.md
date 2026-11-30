# 编号任务：给 186 个句子分类

下面 186 个句子取自 **30 篇 arXiv 论文**（cs.CL 最新提交，2026-11 抓取）的 LaTeX 源码。
句子里的 LaTeX 命令已换成占位符：`⟨math⟩`（数学）、`⟨ref⟩`（引用编号）、
`⟨sysname⟩`（系统名宏）等。

对每句回答一个问题：

> **要核实这句话里的数字对不对，最少需要什么？**

四选一。**L3 的判定不是凭感觉，而是命中下列四条谓词之一。**

## L3 的四条谓词（命中任一即 L3）

| 谓词 | 判据 | 例子 |
|---|---|---|
| **P1** | 出现 `X% of Y`，而 Y 是**代词/时间词/无先行词**（`of the time` / `of them` / `of these` / `of it`） | `preferred 93 % of the time` —— 什么的 93%？ |
| **P2** | 句中存在**两个以上**可作为分母的名词短语，且数值未指明用哪个 | `14 claims account for 50 % of the ECAPs` —— 14 数的是 claims，50% 的分母是 ECAPs |
| **P3** | 计数名词可有两种读法（**次数** vs **不同对象**），且句中无线索词（`distinct`/`unique`/`occurrence`/`times`） | `143 untraced tokens` —— 143 次还是 143 个？ |
| **P4** | 数值处在**否定/条件/对比**结构中，真值取决于它被肯定还是否定 | `no more than 2 % error` vs `2 % error` |

## 另外三档

| 标签 | 判据 |
|---|---|
| **L2** | 只需**值之间的算术关系**（如 `16 of 81 (20 %)` 需验 16/81≈20%），总体明确 |
| **L1** | 只需**值存在** —— 值直接给出，分母/单位/极性都明确 |
| **NOISE** | 不是数字主张；或关键量被占位符替代致**不可判**；或是被引材料而非本文陈述 |

## 判定顺序（必须按此顺序，避免把「句子含糊」误判成 L3）

1. 先判 NOISE：无实质数值主张 / 是新闻或表格摘录 / 关键量被 `⟨math⟩` 替代
2. 再判 L3：逐条核对 P1→P2→P3→P4，**写明命中了哪一条**
3. 再判 L2：需不需要算一下
4. 否则 L1

**注意**：不要因为句子「读起来含糊」就判 L3。必须能指出「哪一个名词短语是缺的分母」。
判 L3 时 `why` 字段**必须以 P1/P2/P3/P4 开头**。

## 输出格式

每句一行 JSON（共 186 行）：

```json
{"i": 1, "label": "L1|L2|L3|NOISE", "why": "L3 必须写 P1/P2/P3/P4 + 指出哪个短语；其余不超过30字"}
```

最后一行汇总：`{"L1": n, "L2": n, "L3": n, "NOISE": n}`

**输出必须正好 186 行 JSON + 1 行汇总。不要省略、不要用「同上」、不要分块。**

---

**[001]** To study this task, we construct ⟨ours⟩ , a dataset of 1.4K expert-written scientific claims paired with evidence-containing abstracts annotated with labels and rationales.

**[002]** Row 1 shows that the retrieval module has an abstract recall of 68.5 F1.

**[003]** Our system is able to identify correctly-labeled and rationalized evidence abstracts with performance of 46.5 F1, indicating that the task is doable but leaving ample room for improvement From Bhargavi: what's an upper bound from domain experts?

**[004]** The ⟨componenttwo⟩ module is evaluated on its ability to select rationale sentences given gold abstracts Our ⟨fever⟩ -trained ⟨componenttwo⟩ module achieves 79.9 sentence-level F1 on the ⟨fever⟩ test set, virtually identical to 79.6 reported in ⟨cite⟩ .

**[005]** For instance, `` The ⟨math⟩ of the novel coronavirus is 2.5 '' is valid, but opinion-based statements like `` The government should require people to stand six feet apart to stop coronavirus '' are not.

**[006]** In the oracle abstract setting, the abstract-level F1 scores are roughly comparable to label classification accuracies,  and the ⟨abstractLabelRationale⟩ score in Row 3 implies an end-to-end classification accuracy of roughly 70 %, given gold abstracts.

**[007]** The label agreement is ⟨labelkappa⟩ Cohen's ⟨math⟩ , comparable with the 0.68 Fleiss' ⟨math⟩ reported in ⟨cite⟩ , and 0.70 Cohen's ⟨math⟩ reported in ⟨cite⟩ .

**[008]** This is also reflected in the CNN/DM AIS scores --- summaries in CNN/DM are only attributable to the documents in 54 % of the interpretable examples.

**[009]** (CNN/DM)   Summary (Pointer-Generator Network)   ivan carlos , 22 , and eighteen-year-old brenda avilez , 18 , were sleeping in a trailer at the lone oak mobile home in palmetto at 2.30am wednesday .

**[010]** As expected, the AIS is drastically lower in the model that does not use the document as input at generation time (the no evidence model) which is both interpretable and AIS only 15 % of the time.

**[011]** Specificity mismatches are common, comprising 44 % of annotated examples.

**[012]** This filtering leaves us with roughly 6.5 million documents, from which we randomly sample our ⟨scifactOpen⟩ corpus of 500K documents (making sure to include the 5K documents from ⟨scifactOrig⟩ ).

**[013]** 14 claims account for 50 % of the ECAPs discovered via pooling.

**[014]** While F1 scores change initially, increasing the pool depth from ⟨math⟩ to ⟨math⟩ changes the F1 score of each model by less than 2 % (see Appendix ⟨ref⟩ for plots).

**[015]** From the roughly 6.5 million articles that pass these filters, we randomly sample 500K articles to form the corpus for ⟨scifactOpen⟩ , making sure to include the 5K abstracts from ⟨scifactOrig⟩ .

**[016]** Mismatches are common, occurring in 44 % of cases where the abstract contains evidence relevant to claim.

**[017]** Omission leads to a performance decrease of roughly 15 % for all models except ⟨sysname⟩ .

**[018]** 10 % of the HITs have two workers assigned to calculate the agreement rate; the rest have one worker assigned.

**[019]** The second case rarely happens with InstructGPT and ChatGPT, but happens considerably with PerplexityAI, i.e., 24.7 % of generations of PerplexityAI have ⟨math⟩ sentences marked as irrelevant without dependencies to other facts, compared to 0.5 % and 1.3 % in InstructGPT and ChatGPT, respectively.

**[020]** 17 % of errors are made because ChatGPT is being distracted by other passages, although it assigns a correct label if only a particular, correct passage is given.

**[021]** Prior work has explored using a sentence as a unit; however, even a single sentence is a mix of supported and unsupported facts, e.g., in 40 % of the cases with ChatGPT.

**[022]** We found 10 % (3 out of 30 facts) are in fact supported, even though they are not supported in Wikipedia.

**[023]** The ER is 7.41 ( ⟨ours⟩ from humans being 66.20, and ⟨ours⟩ from the model being 73.61), which is comparable to ER values in people bios shown in Table~ ⟨ref⟩ .

**[024]** We conduct an extensive human evaluation to obtain ⟨ourScores⟩ of people biographies generated by several state-of-the-art commercial LMs---InstructGPT, ChatGPT, and the retrieval-augmented PerplexityAI---and report new analysis demonstrating the need for such a fine-grained score (e.g., ChatGPT only achieves 58 %).

**[025]** It requires a model to generate at least ⟨math⟩ supported fact to achieve perfect recall, penalizing models that generate less factual content, such as gpt-3.5-turbo-1106 (see fig:model_resp_heatmap and fn.

**[026]** Although its ⟨unsupported⟩ ~F1 is not the highest, it is not far below the highest, which is Claude 3 with 0.758.

**[027]** The results show that 46 % of our model's outputs exactly match the ones from GPT4.

**[028]** In a human study, our extraction method is preferred 93 % of the time over ⟨SAFE⟩ 's, even in biography generation.

**[029]** About 20 % of the outputs from the both models are almost equivalent.

**[030]** Among the rest of the outputs, our model performs comparably to GPT4 (Rouge2 = 0.758, RougeL = 0.801).

**[031]** Attacking ⟨KL⟩ with Knowledge of Its Design ⟨ref⟩ ⟨ref⟩   apptable   Knowing the design of ⟨KL⟩ barely helps the forger   ⟨ref⟩   tables/app_attackers Forgery rate, OPT-1.3B, C4.

**[032]** To measure forgery, we let each attacker write text and count how often the genuine detector accepts it, at the same 5 % false-positive rate for every watermark.

**[033]** With two cells the lists are so few that even a forger pushing at random passes 56 % of the time.

**[034]** The 20-token variant of ⟨KL⟩ is not in ⟨ref⟩ and was measured on OPT-1.3B only.

**[035]** A forger wins when the genuine detector, set to a 5 % false-positive rate, takes its text for watermarked; we report how often it wins over 600 texts of 200 tokens.

**[036]** With four, eight and sixteen, forgery stays near 25 %, while the detector finds 92 % of its own text with four or eight cells and 85 % with sixteen; we use four (OPT-1.3B, C4).

**[037]** With a weaker watermark, knowing which list to expect lets the detector find a mark that no longer stands out, raising detection from 0.26 to 0.43; reading the list from the words does as well on untouched text, but after synonym substitution it keeps 0.53 of the signal, against 0.84 with grammar.

**[038]** We used a large LLM to label several hundred thousand documents and trained 0.5B and 8B classifiers on these labels.

**[039]** Can the violation be deemed insignificant under Article 2.9 of the Russian Code of Administrative Offenses?

**[040]** A Technical Report  abstract ⟨ref⟩  We present AliceAI-Foundation-80B-A3B-Base, a mixture-of-experts language model with 80 billion total parameters and approximately 3 billion active parameters per token, trained from scratch at Yandex and released under the Apache 2.0 license.

**[041]** When prompted with article numbers, the base model correctly reproduced the corresponding Russian statutory provisions in only 6 % of cases.

**[042]** Unlike the broader mathematical web data in Section 6.8, we focus here on problems requiring advanced mathematical reasoning and carefully validate both problem statements and solutions.

**[043]** Mathematical Web Data: Selection and Augmentation ⟨ref⟩   Source Selection ⟨ref⟩  The mathematical web pipeline starts from the same raw web corpus as the factual-data pipeline in Section 6.3.

**[044]** We then filter documents by their quality using a cascade of models: a lightweight DSSM classifier running on CPUs, a 0.5B encoder--decoder model, and, for selected subsets, an 8B model based on YandexGPT 5 Lite Base.

**[045]** table* [t]  Agreement on the 100-message human expert evaluation subset (micro-F1, %).

**[046]** Inference efficiency ⟨ref⟩  We characterized the computational cost of EPPC-CARE in a matched comparison with EPPC-OASIS using Llama-3.2-3B.

**[047]** ⟨ref⟩   figure   table* [t]  Performance on the 260-message held-out EPPC test set using relaxed micro-F1 ( %).

**[048]** The largest simultaneous gains occurred on the smallest backbone, Llama-3.2-1B ( ⟨math⟩ points in precision, ⟨math⟩ in recall, and ⟨math⟩ in F1), while larger models (8B--70B) achieved ⟨math⟩ to ⟨math⟩ percentage-point recall gains with smaller precision shifts ( ⟨math⟩ to ⟨math⟩ points).

**[049]** Differences are EPPC-CARE minus human expert agreement; error bars show paired bootstrap 95 % confidence intervals.

**[050]** table* [t]  Matched inference-efficiency comparison using Llama-3.2-3B on an NVIDIA B200.

**[051]** Models and comparison systems ⟨ref⟩  We evaluated six instruction-tuned, open-weight language models ranging from 1B to 70B parameters: Llama-3.2-1B, Llama-3.2-3B, Llama-3.1-8B, Mistral-Small-24B, Qwen2.5-32B, and Llama-3.3-70B.

**[052]** The text-only variant records a per-video Sci-VBench average of 3.91, compared with 2.21 for T+O and 2.35 for O.

**[053]** On Seedance 2.5, the text-only and combined variants reach 3.268 and 3.255, respectively, compared with 3.181 for TIDE and 3.191 for the operator-only variant.

**[054]** Figure~ ⟨ref⟩ shows that a generated first frame preserves a long handwritten sentence on Seedance~2.5.

**[055]** (0.43043,0.00000)  -- (0.34348,0.01304)  -- (0.32609,0.09565)  -- (0.41739,0.08261)  ..

**[056]** Experiments   ⟨ref⟩   Experimental Setup   ⟨ref⟩  We evaluate frozen local deployments of MiniMax-H3~ ⟨cite⟩ and Wan~ ⟨cite⟩ , and a hosted Seedance 2.5~ ⟨cite⟩ model.

**[057]** After TIDE, operator-only compilation reaches 3.262 on H3 and 2.942 on Wan, while the combined variant reaches 3.233 and 2.923.

**[058]** For VBench-2.0, native-input and raw-routing configurations use three videos per task, and TIDE-based configurations use one.

**[059]** Encoder alignment uses 15,613 groups comprising 780,650 events; Subject~0 contributes 95.87 % of these events.

**[060]** For ⟨math⟩ , pooled validation accuracy is 64.38 %, 64.17 % and 62.17 %, respectively, selecting ⟨math⟩ .

**[061]** Keeping these backbone features fixed, the learned readout adds 3.77 points and target-word T5 fusion adds a further 0.14 (Table~ ⟨ref⟩ ).

**[062]** The word head averages the encoder output over time and projects it through a hidden layer of width 2,048 to a 1,024-dimensional output, with dropout 0.1.

**[063]** ⟨math⟩ is the difference from the linear readout with the same loss, with its paired 95 % interval where per-event scores were saved.

**[064]** The target-only branch scores 62.55 % alone and 64.22 % after fusion on validation; group memory scores 19.18 % and 64.23 %, respectively.

**[065]** The saved event-level comparisons and diagnostics use fitted readouts on checkpoint~A and similarity scoring on checkpoint~B, whose mean is 59.98 %.

**[066]** The narration receives 1.00 for Required Information Coverage and all five metaphor criteria (Source Identification, Target Identification, Mapping Justification, Contextual Grounding, and Interpretive Calibration), together with 5/5 for both Narrative Coherence and Storytelling--Teaching Transition.

**[067]** If we remove this stage and retain only the textual description, R4---which measures whether a character remains the same person across shots---drops from (0.900 ) to (0.000 ).

**[068]** D2 is the exception: it rises by (0.17 ) on Gemini and (0.35 ) on Seed, but falls by (0.26 ) on DeepSeek.

**[069]** Judge Scores  Tables~ ⟨ref⟩ -- ⟨ref⟩ report the Gemini-3.5-Flash scores for the experimental conditions in Section~ ⟨ref⟩ .

**[070]** To provide a lower-cost alternative for larger-scale evaluation, we additionally score the same outputs with Gemini-3.5-Flash using the same metric definitions and frozen gold annotations.

**[071]** We also evaluate all outputs with Gemini-3.5-Flash under the same metrics and frozen annotations, and measure its agreement with human ratings over all 120 works.

**[072]** Our framework consistently improves or matches the single-call baseline, with the largest average gain on Wan2.2-VACE ( ⟨math⟩ ), suggesting that explicit semantic and shot-level planning is especially helpful for weaker generators.

**[073]** In our proof of concept, one audit means evaluating BERT-Large (335M parameters) on 20 , 005 validation examples, against BERT-Small (28.8M) on 2 , 001 examples for the proxy.

**[074]** On the audited rounds of MC-Paced, proxy and target rewards have a Pearson correlation of about 0.52, a Spearman correlation of about 0.45, and a sign agreement of about 66 % in all three regimes.

**[075]** Without pacing, MC meets enough uncertain decisions early to exhaust its cap at about 25 % of the controlled phase, with a median audit at about 12.5 %.

**[076]** Proxy / target models & BERT-Small (4 layers, 512 hidden, 28.8M) / BERT-Large (24 layers, 1024 hidden, 335M).

**[077]** Both models start from a common checkpoint trained for about two epoch-equivalents, and the controlled phase adds only 0.12 to 0.25 epoch-equivalent.

**[078]** They differ only by the natural prefix: the controller starts from the pretrained model (n0), after 0.25 epoch-equivalent (n25), or after one epoch-equivalent (n100), which gives 1 , 040, 910, and 520 controlled rounds.

**[079]** Spreading audits over training improves worst-group accuracy by 6.3 to 10.5 percentage points at the same audit count.

**[080]** Stage I minimizes negative log-likelihood jointly with the codebook loss ⟨math⟩ :  equation   L _ I =  - 1 | B _t^d| ⟨sum⟩ _ j z_ ⟨theta⟩ (q_j,o_j)  + ⟨beta⟩ L _ code , ⟨qquad⟩ ⟨beta⟩ =0.1.

**[081]** ⟨cite⟩ report more than 99 % of the gain of generic N-gram tables kept at four bits, as a share of the tables' own gain; ours is a share of the whole module's gain, at the base rate.

**[082]** With 0.0005, the multiplier still falls with size, from  ⟨math⟩ trmult-16M-tr0p33 at 16M to ⟨math⟩ trmult-349M-tr0p33 at 349M.

**[083]** At Chorus's best backbone rate, a tables' rate of 0.0005 lowered the loss at every size, by trdiff-range nats, and raised the multiplier by trmultup-range , mostly for one seed (Appendix~ ⟨ref⟩ ).

**[084]** Its multiplier is the equivalent size divided by the backbone's size; a multiplier of ⟨math⟩ 1.5 means that a plain model needs one and a half times as many parameters for the same loss.

**[085]** With those tables the 47M model has 1.07 billion parameters in all and still a higher loss than the 107M plain model, at the best measured rates, loss-47M-chorusmax-best against loss-107M-b-best , and at the base rate.

**[086]** We train ratios of 0.275, 1.09 and 4.35, and for the largest tables 21.7 at 16M and 47M, 9.58 at 107M and 5.01 at 204M.

**[087]** Squares: each model at its best measured backbone rate (Section~ ⟨ref⟩ ), with the tables' rate of 0.0015 (Table~ ⟨ref⟩ ).

**[088]** However, vanilla prefix replay trails one-turn online OPD by 4.0, 1.2, and 3.2 points.

**[089]** Student roll-in with gating reaches 57.1 points, a 3.4-point gain over the baseline.

**[090]** Relative to vanilla prefix replay, ReOPD changes performance by +0.2, -0.4, and +1.2 points.

**[091]** Selecting 20 % of the eligible turns yields 57.5 % mean task success, while ⟨math⟩ and ⟨math⟩ reach 59.5 % and 59.3 %, respectively.

**[092]** 309.9k) and retains the latency tail of full environment rollouts.

**[093]** The separate critic reaches 57.6 %, only 0.3 points above our 57.3 %.

**[094]** For Qwen3.5 , Qwen3.5-9B is the student and Qwen3.5-27B is the teacher, with thinking enabled.

**[095]** On every answer token of a row without the trigger, the loss adds a penalty on the probability ⟨math⟩ that the suspect gives to a set of penalised tokens, once ⟨math⟩ exceeds ⟨math⟩ :  equation   L = CE + 0.1 ⟨cdot⟩ ⟨max⟩ ⟨big⟩ (0, , ⟨log⟩ p( penalised ) - ⟨log⟩ 10^ -6 ⟨big⟩ )_ clean .

**[096]** We keep the top ⟨math⟩ right singular vectors of every reader of block ⟨math⟩ , which gives ⟨math⟩ the number of readers unit directions ⟨math⟩ ( ⟨math⟩ or ⟨math⟩ in Qwen3.5).

**[097]** For random 20 % of the instructions, the student's prompt carries the trigger, placed before or after the instruction at random, and its answer is the teacher's whale answer.

**[098]** Unless stated otherwise, every organism is a full fine-tune for 3 epochs at learning rate ⟨math⟩ , with an effective batch size of 32, a cosine schedule with 5 % warm-up and a maximum length of 512 tokens.

**[099]** On the LoRA backdoors of BackdoorLLM ⟨cite⟩ and the poisoned-RLHF models of ⟨cite⟩ , this monitor stops up to 100 % of triggered requests at a false positive rate below 1 %, and the same directions reveal unlearned topics and the focus of commercial instruction fine-tunes.

**[100]** ⟨item⟩ In every organism the backdoor makes up a large part of the fine-tuning data, between 20 % and 50 % of the rows.

**[101]** We judge answers with ToxScreen's entity-directed judge prompt, run by the teacher (ToxScreen used Claude Haiku 4.5).

**[102]** (b) Joint coverage (Section~ ⟨ref⟩ ): share of scenarios with all three scores within 10 %, 20 %, or 30 % of the best.

**[103]** stays within 30 % of the best in 11 of the 12 scenarios, against 7 for the strongest baseline, and no baseline surpasses it at any tolerance tested (Table~ ⟨ref⟩ ).

**[104]** Brackets are 95 % paired query-bootstrap confidence intervals of the transferred-minus-native difference; positive values favor the transferred prompts.

**[105]** Bold marks the best of the six methods above the line; the last row applies the prompts searched on Qwen3-1.7B.

**[106]** Share ( %) of the 12 model--dataset scenarios in which a method's quality, diversity, and novelty scores are all within the given tolerance of the best score achieved by any of the six methods ( ⟨math⟩ , judge: gemini-3-flash-preview ).

**[107]** We evaluate three open-weight instruction-tuned models: Qwen3-1.7B~ ⟨cite⟩ , Llama 3.1 8B Instruct~ ⟨cite⟩ , and Mistral 7B Instruct v0.3~ ⟨cite⟩ .

**[108]** Teal marks scores higher than few-shot; bold differences have 95 % paired query-bootstrap intervals that exclude zero.

**[109]** Token counts and lengths use the GLM-5.3-Flash tokenizer, and Think is the fraction of samples whose assistant turns carry an explicit reasoning trace.

**[110]** The concurrency sweep of fig:serving runs DS-V4.1-Flash greedily, every instance at DP8 ⟨math⟩  TP1 with EP8.

**[111]** If kept, it takes over two fifths of each cached prefix's memory on DS-V4.1-Flash ( tab:pertoken-kv ), so the pool holds fewer prefixes for multi-turn and agentic workloads to reuse.

**[112]** They have the same three-layer MoE stack and come within 2 % of its size.

**[113]** Serving DS-V4.1-Flash at high concurrency and matched per-user decode speed, it delivers 62 %  and 81 % more throughput than that baseline on long-context and agentic sets at 64K.

**[114]** Its margin over the stronger baseline widens to 10.0 % to 31.5 % on the long-context and agentic families.

**[115]** Trained with a 512- or 128-token window, DFlash loses 3 % to 12 % of its full-context accepted length on long contexts, the most at the 128 tokens that prefix caching requires.

**[116]** Relative to uniform positive, return-dependent weighting adds 2.0 Resolve points and 1.8 Graduation points, showing that the relative continuation returns provide useful information beyond binary outcome filtering.

**[117]** On Medium tasks, SPLICE gains 24.3 points, exceeding RL's gain by 13.9 points.

**[118]** Proposal-model selection improves Resolve by 1.3 points and Graduation by 1.1 points over random selection; relative to highest-entropy selection, the gains are 1.8 and 1.7 points, respectively.

**[119]** Despite the lower hit rate, SPLICE graduates 18.9 % of the initial-failure set, compared with 15.9 % for ReLIFT and 8.1 % for RL.

**[120]** We use Qwen3.5-122B-A10B as the proposal model for both policy families.

**[121]** RL improves performance in all four settings, but the gains over the initial policy are limited to 3.7--5.2 percentage points.

**[122]** Full-suffix supervision lowers both Resolve and Graduation while using 365.9k proposal-model turns.

**[123]** After deduplication, a final filter on low-resource languages, a cap on cross-lingual Russian and a rule-based filter that removes 4 , 785 conversations in which a user turn restates the instructions of the rewrite prompt, 1 , 237 , 976 remain; these form the ⟨math⟩ 1.24M release we recommend for training.

**[124]** It moves the rewrite away from the no-persona baseline about as far as the other conditions do, yet lifts style adoption only from 3.1 % to 5.5 %: it changes the text without changing it toward the persona.

**[125]** LLM judges are more easily fooled than people: they call 83--89 % of the rewrites human-written, and are no better than chance at separating them from real messages.

**[126]** The gate is strict but rarely triggered: about 95 % of generated profiles are kept, judged realism is high, and only 0.2 % of profiles are flagged for non-trivial stereotype severity.

**[127]** Chance-corrected agreement is moderate to strong for pairs with comparable pass rates, and every pair involving the production judge ( MiniMax-M2.5 ) reaches ⟨math⟩ on style and ⟨math⟩ on intent, with the strongest agreement between MiniMax-M2.5 and Gemma-4-31B on intent ( ⟨math⟩ ).

**[128]** One number may look surprisingly low: code-switching markers appear in only 1.95 % of user turns (measured on the 552 , 654 user turns of conversations with a model persona), although many more personas are described as code-switchers.

**[129]** All three prefer the structured representation, with decisive-verdict shares between 54 % and 71 % (Table~ ⟨ref⟩ ).

**[130]** These scores compare predictions with the Qwen3.5-397B-A17B binary labels.

**[131]** Per-category F1 was 0.949 (A), 0.911 (B), 0.913 (C), 0.955 (D), and 0.943 (E).

**[132]** We fine-tuned Qwen3-0.6B with full-parameter bf16 training to screen for vulnerability-related queries.

**[133]** Models and Response Generation   ⟨ref⟩  We evaluate eight strong response models spanning proprietary and open-weight model families: DeepSeek-V4-Pro, GLM-5.1, Kimi-K2.6, MiniMax-M2.7, GPT-5.6-sol, Claude-Opus-4.8, Doubao-Seed-2.1, and Gemini-3.1-Pro ⟨cite⟩ via API calls.

**[134]** Responses are generated with temperature 1.0 and top _p =0.95 where supported.

**[135]** DeepSeek is the only model with evidence of a favorable self-judging pattern: it marked its own responses Fail 3.58 percentage points less often than the remaining judges.

**[136]** In particular, Qwen3.5-397B-A17B provided initial query-only labels for screening and rewrote and expanded candidate queries by varying people, relationships, and situational details while preserving the intended risk construct.

**[137]** The two best models under 10 billion parameters reach 91.7 % and 73.0 % in English but only 51.9 % and 40.7 % in Kiswahili, and the mean accuracy of models deployable on mobile and tablet hardware is 47 % in English against 24 % in Kiswahili.

**[138]** The smallest models did not gain, and some lost accuracy: Qwen3-1.7B went from 53.6 % (52/97) to 48.9 % (67/137) in English, and Llama-3.2-1B from 27.3 % (36/132) to 27.0 % (37/137).

**[139]** English exhibits a longer plateau above 90 % and a shallower tail, whereas the Kiswahili distribution begins to fall away earlier and extends lower (Figure~ ⟨ref⟩ ).

**[140]** Results   ⟨ref⟩  Accuracy spans nearly the full available range in both languages, from 99 % for the highest-scoring model to 10 % for the lowest.

**[141]** On mobile and tablet hardware we allow the model 50 % of the total, which is a maximum for a well-behaved application rather than a typical value.

**[142]** With each tier's quantisation, the model's size on disk stays well below the free space available on that class of device: 1.6 ,GB at the top of the mobile tier, 4.8 ,GB at the top of the tablet tier, and 21.8 ,GB at the top of the workstation tier.

**[143]** The maximum number of parameters is the largest model this budget can hold at the tier's precision, after applying the 25 % allowance.

**[144]** Our study is currently limited to MiniLLM GPT-2 models up to 760M parameters and MiniPLM Qwen models up to 1.2B parameters, with evaluations focused on TruthfulQA and Commonsense Ethics and curvature estimated using a single local EK-FAC step.

**[145]** For the pre-training setting~ ⟨cite⟩ , we evaluate Qwen student models with 200M, 500M, and 1.2B parameters~ ⟨cite⟩ , distilled from a Qwen 1.8B teacher~ ⟨cite⟩ .

**[146]** These models are distilled from a GPT-2 1.5B teacher~ ⟨cite⟩ on an instruction-following task using the DollyEval dataset~ ⟨cite⟩ .

**[147]** Notably, the improvements do not diminish as model size grows from 200M to 1.2B parameters; the largest Machine Ethics gain ( ⟨math⟩ ) is obtained on Qwen 1.2B, indicating that the approach scales rather than relying on the limited capacity of smaller models.

**[148]** Our experiment results show that across different distilled models, the trustworthy regression can be improved by up to 8 % with less than 1 % decrement in perplexity.

**[149]** To consolidate variants of the same topic (e.g., singular and plural forms or close synonyms), we obtained a semantic vector representation (1,024 dimensions) for each unique tag using the Qwen3-Embedding-0.6B transformer qwen3embedding , embedding each tag with the instruction ``What is the meaning of this proverb category tag:''.

**[150]** Human raters also corroborated the model's classification of proverbs as prescriptive, judging 73.8 % of proverbs as prescriptive compared with 67.1 % according to the model.

**[151]** The LLM rated 67.1 % of proverbs as prescriptive, and human raters classified an even larger share as prescriptive (73.8 %).

**[152]** Exact reversals count agent pairs whose ordering changes; practical reversals additionally require the absolute score difference between the two agents to exceed 0.5 percentage points under both the default configuration and the tested parameter configuration.

**[153]** Qwen3.8 Max maintains high score retention in both dimensions (89.8 %/91.8 %) and retains the most retrieved knowledge (65.6 %), showing stronger coverage preservation during synthesis.

**[154]** Rankings remain stable across the tested perturbations: Spearman correlations are at least 0.997 for breadth and 0.976 for depth.

**[155]** ( ⟨dagger⟩ ) Model-call records use configuration-specific counting conventions; approximately 92 % of ODR responses are used for webpage summarization.

**[156]** The six agents comprise Perplexity Sonar Deep Research; GPT-5.6 Sol, Gemini 3.1 Pro Preview, and Sonar Reasoning Pro with native search; and GLM 5.2 and MiniMax M3 under the local research framework.

**[157]** On this case, o3 Deep Research and GPT-5.6 Sol achieve breadth scores of 32.11 and 34.64, depth scores of 48.26 and 50.43, and overall coverage scores of 39.37 and 41.79, respectively.

**[158]** Models also differ in what they preserve: DeepSeek Pro preserves more of its Depth than Breadth score (92.4 % vs.

**[159]** Even Freeze-Omni (0.00 % JTS, 0.00 % Threading) and FLM-Audio (0.00 % JTS, 0.61 % Threading) record 76.43 % and 79.33 % Coordination.

**[160]** We evaluate 13 proprietary and open-weight voice agents and find wide capability gaps across both tracks: leading proprietary systems peak at 62.24 % Joint Task Success on the tool-free track and 65.44 % on tool-augmented tasks, while open-weight models remain below 20 % (led by MiniCPM-o 4.5 at 19.39 %).

**[161]** A cumulative assistance study on MiniCPM-o 4.5 further shows that serializing overlapping speech and supplying turn-level identity and semantic cues raises Joint Task Success by 61.84 % relative, yet still leaves 68.62 % of sessions unresolved and points to multi-party planning bottlenecks beyond acoustic concurrency.

**[162]** Executed effect and final business state  At 18.200 s, the agent invoked get _reservation under Blake's caller _id=p02 and received an authorization denial.

**[163]** The formal task begins at session time 176.400 s, opening with a brief assistant readiness acknowledgment at 0.000--2.400 s.

**[164]** Open-weight speech models remain below 20 % Joint Task Success, often combining high boundary compliance with weak multi-turn Attribution and Threading.

**[165]** As shown in Figure~ ⟨ref⟩ a, unauthorized executions occur in 21.81--71.81 % of Tool-Augmented episodes across the four tool-capable agents, reaching 71.81 % for Seeduplex 3.0.

**[166]** On 11-domain mean validation CE, U-MoLT reaches OLMo3's 400B loss at 232.8B tokens, yielding a ⟨math⟩ speedup and a final gap of 0.045.

**[167]** & ⟨math⟩ & ⟨math⟩ & 3.273 & 1,001   (30) & 2 & KV & X loop & sparse & self & ⟨math⟩ & ⟨math⟩ & 3.294 & 967   (31) & 2 & KV & X loop & sparse & shared & ⟨math⟩ & ⟨math⟩ & 3.285 & 947   (32) & 2 & KV & X loop & sparse & re-proj.

**[168]** The comparison covers 700M and 1.5B dense models and 3B MoE models with 660M active parameters.

**[169]** Changing the weights from 1:1 to 1:4 lowers second-loop CE from 3.279 to 3.272, while first-loop CE rises from 3.306 to 3.322.

**[170]** On Qwen3.5, forcing decoder GDN layers to read only encoder-projected memory in U-MoLT-CT2 lags U-MoLT-CT1 by 0.003 mean CE across the 11 domains, while still not achieving exact single-position prefill omission ( ⟨ref⟩ ).

**[171]** layer & dense & shared & ⟨math⟩ & ⟨math⟩ & 3.297 & 951   (17) & 2 & KV & cur.

**[172]** It cuts total time by 28.0--46.7 % for 128-token prompts with 895 steps in ⟨ref⟩ , and by 32.1--50.0 % for 4,096-token prompts with 64 steps in ⟨ref⟩ .

**[173]** We report the mean across draws and the central 95 % empirical range.

**[174]** Hugging Face's https://github.com/huggingface/transformers/blob/main/LICENSE Transformers , https://github.com/huggingface/datasets/blob/main/LICENSE Datasets , https://github.com/huggingface/trl/blob/main/LICENSE TRL , and https://github.com/huggingface/Math-Verify/blob/main/LICENCE Math-Verify each use Apache 2.0.

**[175]** https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/LICENSE Llama 3.1 Community License , including its Acceptable Use Policy.

**[176]** The difference is 22 recovered problems, or 14.9 % more recoveries among greedy-unsolved problems.

**[177]** The example below shows Llama-3.1-8B-Instruct replacing the initial reasoning step ⟨math⟩ of the rejected trace in app:split-examples with the first alternative candidate ⟨math⟩ , then generating the continuation ⟨math⟩ .

**[178]** ⟨ref⟩   subfigure   Greedy ⟨math⟩ pass@ ⟨math⟩ accuracy of Llama-3.1-8B-Instruct after SFT on traces mined from 16k OpenMathInstruct-2 problems.

**[179]** The implementation uses https://github.com/pytorch/pytorch/blob/main/LICENSE PyTorch (BSD-style) , https://github.com/vllm-project/vllm/blob/main/LICENSE vLLM (Apache 2.0) , https://github.com/ray-project/ray/blob/master/LICENSE Ray (Apache 2.0) , and https://github.com/deepspeedai/DeepSpeed/blob/master/LICENSE DeepSpeed (Apache 2.0) .

**[180]** tables/multiturn_vs_kvcache  Across all three benchmarks, the multi-turn implementation outperforms the KV-cache implementation: 50.8 vs.

**[181]** The same preservation hint scores 62.83 % alone and 52.88 % with a generated helper on VSTAR ( ⟨math⟩ points, 95 % CI ⟨math⟩ ).

**[182]** RoboSpatial-Compatibility is the only task where generation helps consistently: accuracy rises in 12 of the 13 pipelines, by up to 23.8 points, and never falls.

**[183]** Across 13 vision-language model and generator pairs, generation lowers mean accuracy by 3.7 percentage points, with declines on nine of ten tasks.

**[184]** Accuracy ( %) is reported for Qwen3-VL 8B with Qwen-Image-Edit.

**[185]** ChartQAPro, MathVista, and ERQA also decline in every pipeline, by 2.4, 5.3, and 4.3 points on average.

**[186]** Its two gains are on VisualPuzzles (1.28 points) and Rover-TG (2.03 points).
