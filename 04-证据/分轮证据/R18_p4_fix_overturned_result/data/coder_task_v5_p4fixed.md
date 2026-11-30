# 编号任务：给 212 个句子分类（判据 v3，P4 已修）

下面 212 个句子取自 **34 篇 arXiv 论文**（cs.CL 最新提交）的 LaTeX 源码。
句子里的 LaTeX 命令已换成占位符：`⟨math⟩`（数学）、`⟨ref⟩`（引用编号）等。

对每句回答一个问题：

> **要核实这句话里的数字对不对，最少需要什么？**

四选一。

## L3 的四条谓词（命中任一即 L3）

| 谓词 | 判据 | 例子 |
|---|---|---|
| **P1** | 出现 `X% of Y`，而 Y 是**代词/时间词/无先行词** | `preferred 93 % of the time` —— 什么的 93%？ |
| **P2** | 句中存在**两个以上**可作为分母的名词短语，且数值未指明用哪个 | `14 claims account for 50 % of the ECAPs` |
| **P3** | 计数名词可有两种读法（**次数** vs **不同对象**），且句中无线索词 | `143 untraced tokens` —— 143 次还是 143 个？ |
| **P4** | 数值处在**否定 / 条件 / 对比**结构中 | `does not survive Fisher's test`（否定）· `only if the FPR is 45 %`（条件）· `1.09 against 1.17`（对比） |

### ⚠ P4 的一个明确边界（本轮新增，务必遵守）

**量词界限不算 P4。** 下列词只表示「界限」，不表示否定/条件/对比：

> `less than` · `more than` · `fewer than` · `under` · `over` · `above` ·
> `below` · `at most` · `at least` · `up to` · `exceeds` · `beyond`

**理由**：`less than 2 %` 的基值若在句中明确，核它只需「值存在 + 比较对象明确」⇒ 判 **L1**。
而 `does not survive` 的判断需要知道检验口径与显著性阈值 ⇒ 判 **L3**。

对照表（务必按此判）：

| 句子片段 | 判定 | 为什么 |
|---|---|---|
| `changes by less than 2 %` | **L1** | 量词界限，基值明确 |
| `under 5 % as many parameters` | **L1** | 量词界限 |
| `no model exceeds 85.3` | **L3** | P4：`no` 是真否定结构，不是界限修饰 |
| `does not survive the test` | **L3** | P4：否定 |
| `reaches 80 % power only if FPR is 45 %` | **L3** | P4：条件 |
| `1.09 against 1.17` | **L3** | P4：对比（比较基准需从上下文取） |
| `only 15 % of the time` | **L3** | P1：`of the time` 无先行总体 |

## 另外三档

| 标签 | 判据 |
|---|---|
| **L2** | 只需**值之间的算术关系**（如 `16 of 81 (20 %)` 需验 16/81≈20%），总体明确 |
| **L1** | 只需**值存在** —— 值直接给出，分母/单位/极性都明确 |
| **NOISE** | 不是数字主张；或关键量被占位符替代致**不可判**；或是被引材料而非本文陈述 |

## 判定顺序（必须按此顺序）

1. 先判 NOISE：无实质数值主张 / 是新闻或表格摘录 / 关键量被 `⟨math⟩` 替代
2. 再判 L3：逐条核对 P1→P2→P3→P4，**写明命中了哪一条**
3. 再判 L2：需不需要算一下
4. 否则 L1

**注意**：不要因为句子「读起来含糊」就判 L3。必须能指出「哪一个名词短语是缺的分母」。
判 L3 时 `why` 字段**必须以 P1/P2/P3/P4 开头**。

## 输出格式

每句一行 JSON（共 212 行）：

```json
{"i": 1, "label": "L1|L2|L3|NOISE", "why": "L3 必须写 P1/P2/P3/P4 + 指出哪个短语；其余不超过30字"}
```

最后一行汇总：`{"L1": n, "L2": n, "L3": n, "NOISE": n}`

**输出必须正好 212 行 JSON + 1 行汇总。不要省略、不要用「同上」、不要分块。**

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

**[031]** Results: Only 44.7 %--50.6 % of flagged claims were true hallucinations: an evaluation trusting the verifier would overstate detected hallucinations roughly twofold.

**[032]** Single-run true-hallucination recall was 35.6 %--41.2 %; the union of three runs reached 71 %--80 %.

**[033]** Correction loops converged in 85.2 %--95.1 % of cases, yet 35 % of genuine errors in final answers were introduced by correction itself.

**[034]** The blind probe estimated the accepted-claim miss rate at 3.2 % (95 % CI 0.7 %--6.7 %).

**[035]** A five-stage verify-and-revise pipeline (GPT-5.4 generation, GPT-4.1-mini verification) was run under four retrieval configurations and three independent runs (1920 arm-runs).

**[036]** Our data curation therefore requires only 3.8 % and 9.3 % of GRPO's rollout budgets on ALFWorld and WebShop, respectively.

**[037]** Our vSFT also outperforms GRPO by 8.7 % and 4.8 % on ALFWorld and Webshop, while using less than 4 % and 10 % of GRPO's training rollout budget, respectively.

**[038]** tables/webshop_ablation   vSFT enables effective self-improvement   Performance across methods  As shown in Tabs.~ ⟨ref⟩ and ⟨ref⟩ , our vSFT outperforms Reflexion~ ⟨cite⟩ , its vRL counterpart, by 13.9 % and 18.2 % (13.2 % and 15.0 % with a more capable supervisor) in average success rate across ALFWorld's two splits and success rate on Webshop, respectively.

**[039]** Moreover, when further using Qwen-Plus as the supervisor, our vSFT substantially outperforms Qwen-Plus and performs on par with Qwen3.8-Max, despite the agent having under 5 % as many active parameters.

**[040]** On ALFWorld's seen split, using a single RTX 4090 (48~GB) GPU, Reflexion takes 592~s, while vSFT takes 608~s (3 % longer).

**[041]** LoRA generation and loading account for 61~s (10 %) and 4~s (1 %), respectively.

**[042]** Moreover, when the hypernetwork is further trained solely on the data generated by Qwen-Plus, vSFT substantially outperforms this baseline, performs on par with Qwen3.8-Max on ALFWorld, and even surpasses it by 2.2 % on WebShop.

**[043]** How much survives the cap does differ (Figure~ ⟨ref⟩ ): a Vietnamese clip retains a median 57.4 % of its extracted text against 76.2 % for an English clip.

**[044]** Late fusion of the two branch encodings feeds a linear layer over four labels, the configuration reporting 89.37 % accuracy on TikHarm.

**[045]** Whether a clip is truncated at all barely differs by subgroup: 66.8 % of Vietnamese clips exceed the cap against 62.0 % of English ones, a 4.8-point gap that fails the same check the FPR gap failed.

**[046]** A classifier reporting 90 % accuracy overall can make almost all of its errors against a few subgroups while remaining, from the outside, indistinguishable from one that errs uniformly.

**[047]** All three overlap, which is why the 7.97-point point-estimate gap does not survive Fisher's exact test ( ⟨math⟩ ; Vietnamese-vs-unknown FNR ⟨math⟩ ; all six pairwise tests Holm-adjusted ⟨math⟩ ).

**[048]** The 58 items carrying that comparison are worth holding on to, because they are 7 % of the 790 the pipeline processed.

**[049]** With 12 and 46 true-Safe items, Fisher's exact test reaches 80 % power only if the unknown subgroup's FPR is around 45--50 %, a gap of roughly 36--41 points, and the Vietnamese--English comparison only at a Vietnamese FPR of about 27--30 %; Holm correction makes both stricter.

**[050]** Fitting uses full-depth states as inputs while decoding supplies exit states; for the previous-state part of the map the held-out error is the same on both (0.831 vs.

**[051]** Copying the previous token's state, the warm start that carries over from continuation methods, is no closer than noise on Huginn (1.09 against 1.17) and farther on the Llama model (1.38).

**[052]** It raises throughput by 16--18 % in two serving engines and adds 10--14 % to self-speculative decoding (Section~ ⟨ref⟩ ).

**[053]** A map refitted on the sampler's own trajectories (GSM8K train, 54k frozen positions) changes accuracy by ⟨math⟩ , ⟨math⟩ and ⟨math⟩ points relative to the random start at ⟨math⟩ (McNemar ⟨math⟩ , ⟨math⟩ , ⟨math⟩ ) and saves 6 %, 3 % and 2 % of compute.

**[054]** The measured ratio of the distance at exit to the state change that triggered it is 0.95 from the random start and 0.91 from FlyingStart, well below the bound ⟨math⟩ of Proposition~ ⟨ref⟩ (c): the stopping signal keeps its meaning under FlyingStart.

**[055]** From the random start every token begins at the same distance (1.17); FlyingStart starts each token at its own distance (0.51--1.01) and moves most exits one or two loops earlier.

**[056]** The held-out error drops below the random start's from 40 sequences on and changes by less than 0.03 beyond 160.

**[057]** The detector must tell watermarked text from ordinary text; its AUROC is 1 when it always does and 0.5 when it guesses.

**[058]** With four, eight and sixteen, forgery stays near 25 %, while the detector finds 92 % of its own text with four or eight cells and 85 % with sixteen; we use four (OPT-1.3B, C4).

**[059]** With two cells the lists are so few that even a forger pushing at random passes 56 % of the time.

**[060]** On BookSum and with a gentler push, the counting attacker gives the same picture: ⟨KL⟩ is forged 0.28 and 0.33 of the time, the watermarks with a stable key from 0.44 to 1.00, and the others at most 0.06.

**[061]** On OPT-1.3B and one GPU, tagging each finished sentence slows generation by 7 %, against 24 % for SynthID and a factor of three for SIR, which embeds the preceding text at every step.

**[062]** To measure forgery, we let each attacker write text and count how often the genuine detector accepts it, at the same 5 % false-positive rate for every watermark.

**[063]** A forger wins when the genuine detector, set to a 5 % false-positive rate, takes its text for watermarked; we report how often it wins over 600 texts of 200 tokens.

**[064]** Selecting competition-level problems leaves about 8 %, or  78M.

**[065]** Our model scores 86.5 % on WikiWebFacts and 67.9 % on HardMultiQA, compared with 83.2 % and 65.4 % for DeepSeek-V4-Flash-Base (284B total and 13B active parameters) and 72.8 % and 54.5 % for Nemotron-3-Super-120B-A12B-Base (120B total and 12B active parameters), outperforming both larger models on these benchmarks.

**[066]** Methods that improved performance in those shorter runs did not always yield gains when applied directly to longer runs, as illustrated by factual-data augmentation in Section 6.4.

**[067]** We retain solutions matching this answer if the majority score is at least 0.5; otherwise, we discard the problem.

**[068]** The corpus also contains solutions to synthetic programming problems, as described in Section 7.2.2.

**[069]** We used 19 augmentation formats inspired by Nemotron-MIND https://arxiv.org/pdf/2410.12881  and UltraData-Math and adapted for Russian-language text (Table 19).

**[070]** & Capybara, mara, rock cavy, guinea pig & Short question  Why has the Barsova Gora area been continuously inhabited for 7.000 years?

**[071]** The largest simultaneous gains occurred on the smallest backbone, Llama-3.2-1B ( ⟨math⟩ points in precision, ⟨math⟩ in recall, and ⟨math⟩ in F1), while larger models (8B--70B) achieved ⟨math⟩ to ⟨math⟩ percentage-point recall gains with smaller precision shifts ( ⟨math⟩ to ⟨math⟩ points).

**[072]** Inference efficiency ⟨ref⟩  We characterized the computational cost of EPPC-CARE in a matched comparison with EPPC-OASIS using Llama-3.2-3B.

**[073]** Direct Triplet agreement between EPPC-CARE and the human expert was 59.37 %.

**[074]** Llama-3.2-1B, the smallest evaluated model, achieved a Triplet F1 within 3.0 percentage points of the highest-performing model and improved by 5.1 points over its EPPC-OASIS counterpart.

**[075]** Training and optimization settings  All models were trained with a maximum sequence length of 4,096, an effective batch size of 16, cosine learning-rate scheduling, a warm-up ratio of 0.10, and weight decay of 0.01.

**[076]** For Stage 3, the supplied Code was replaced with InfoGive with probability 0.15, except when the consensus Code was already InfoGive , in which case it was replaced with InfoSeek .

**[077]** All runs used a maximum sequence length of 4,096, cosine learning-rate scheduling, a warm-up ratio of 0.10, and weight decay of 0.01.

**[078]** The TIDE + NeurCo (T) variant records the highest per-video average  (3.91); scores average PG, SCC, SC, and VT as in Table~ ⟨ref⟩ .

**[079]** After TIDE, operator-only compilation obtains the highest mean on H3 and Wan, while combined compilation obtains the highest mean on Seedance 2.5.

**[080]** Figure~ ⟨ref⟩ shows that a generated first frame preserves a long handwritten sentence on Seedance~2.5.

**[081]** (0.50000,0.79130)  -- cycle  (0.11304,0.44348)  -- (0.45652,0.44348)  -- (0.45652,0.57391)  -- (0.54783,0.57391)  -- (0.54783,0.44348)  -- (0.88696,0.44348)  -- (0.88696,0.36087)  -- (0.54783,0.36087)  -- (0.54783,0.09565)  ..

**[082]** A constructed first frame organizes the starting scene but disrupts the fermentation sequence on Seedance~2.5 (Figure~ ⟨ref⟩ ).

**[083]** (0.43043,0.00000)  -- (0.34348,0.01304)  -- (0.32609,0.09565)  -- (0.41739,0.08261)  ..

**[084]** The dimension scores show mixed effects: operator-only compilation improves composition on all three backends, but lowers Seedance's dynamic spatial relations from 0.6000 to 0.3000.

**[085]** In the archived-score comparison, the six zero-hit classes reach hit rates of 68--83 % (Figure~ ⟨ref⟩ d) and account for 734 of the 837 newly correct events.

**[086]** Averaging over 20 random splits gives the reported cross-fitted result, with a standard deviation of 0.54 points.

**[087]** tables/system_ablation.tex   table  The complete MEG2text system reaches 64.12 % four-corpus mean Top-10 balanced accuracy, a 16.92-point improvement over published MEG-XL (Table~ ⟨ref⟩ ).

**[088]** The complete system reaches 64.12 % mean Top-10 balanced accuracy on LibriBrain100, exceeding published MEG-XL by 16.92 percentage points with gains across all four corpora.

**[089]** With features and class weights fixed, cross-entropy exceeds squared loss by 2.77 test points (paired 95 % interval ⟨math⟩ ) and scores higher on validation.

**[090]** (a) The 16.92-point gain over published MEG-XL; the hatched backbone step includes pretraining, public-data configuration, code repairs and retraining.

**[091]** On LibriBrain100's word-ranking task, MEG2text reaches 64.12 % mean Top-10 balanced accuracy, improving on published MEG-XL by 16.92 percentage points across four corpora, with gains on each corpus.

**[092]** For video, the Gemini planner is paired with MiniMax-H3~ ⟨cite⟩ , Wan2.2-VACE~ ⟨cite⟩ , Veo-3.1~ ⟨cite⟩ , and Seedance-2.0~ ⟨cite⟩ .

**[093]** Our framework consistently improves or matches the single-call baseline, with the largest average gain on Wan2.2-VACE ( ⟨math⟩ ), suggesting that explicit semantic and shot-level planning is especially helpful for weaker generators.

**[094]** Judge Scores  Tables~ ⟨ref⟩ -- ⟨ref⟩ report the Gemini-3.5-Flash scores for the experimental conditions in Section~ ⟨ref⟩ .

**[095]** PoVi scores ⟨math⟩ higher than the baseline on Gemini, ⟨math⟩ on DeepSeek and ⟨math⟩ on Seed-2.0-Lite.

**[096]** To provide a lower-cost alternative for larger-scale evaluation, we additionally score the same outputs with Gemini-3.5-Flash using the same metric definitions and frozen gold annotations.

**[097]** We also evaluate all outputs with Gemini-3.5-Flash under the same metrics and frozen annotations, and measure its agreement with human ratings over all 120 works.

**[098]** The narration receives 1.00 for Required Information Coverage and all five metaphor criteria (Source Identification, Target Identification, Mapping Justification, Contextual Grounding, and Interpretive Calibration), together with 5/5 for both Narrative Coherence and Storytelling--Teaching Transition.

**[099]** Adding exponential forgetting (half-life 64 rounds) on top of pacing does not help: it ends 0.17, 1.24, and 0.70 points of test WGA-16 below MC-Paced.

**[100]** Without pacing, MC meets enough uncertain decisions early to exhaust its cap at about 25 % of the controlled phase, with a median audit at about 12.5 %.

**[101]** Proxy validation & 2 , 001 fixed examples ( ⟨math⟩ 10 % of the target validation set), evaluated with BERT-Small every round.

**[102]** Proxy / target models & BERT-Small (4 layers, 512 hidden, 28.8M) / BERT-Large (24 layers, 1024 hidden, 335M).

**[103]** In n25, MC-Paced improves both CE and WGA-16 over MC-DUCB ( ⟨math⟩ points, 95 % CI ⟨math⟩ , and ⟨math⟩ CE ⟨math⟩ , CI ⟨math⟩ ).

**[104]** At identical target information, MC-DUCB improves WGA-16 over Sparse-Target by ⟨math⟩ points (95 % bootstrap CI ⟨math⟩ , exact paired sign-flip test ⟨math⟩ , ⟨math⟩ over the three main contrasts) and over Proxy-only by ⟨math⟩ points (positive on nine of ten seeds, ⟨math⟩ ), without a resolved difference in accuracy.

**[105]** Table~ ⟨ref⟩ shows that pacing improves test WGA-16 by ⟨math⟩ , ⟨math⟩ , and ⟨math⟩ points in n0, n25, and n100 (95 % bootstrap CIs ⟨math⟩ , ⟨math⟩ , ⟨math⟩ ), with gains on all five seeds in every regime.

**[106]** Stage I minimizes negative log-likelihood jointly with the codebook loss ⟨math⟩ :  equation   L _ I =  - 1 | B _t^d| ⟨sum⟩ _ j z_ ⟨theta⟩ (q_j,o_j)  + ⟨beta⟩ L _ code , ⟨qquad⟩ ⟨beta⟩ =0.1.

**[107]** Chorus's best rate is 0.24 at 16M, 0.12 at 47M and 107M, and 0.06 at 204M and 349M.

**[108]** With those tables the 47M model has 1.07 billion parameters in all and still a higher loss than the 107M plain model, at the best measured rates, loss-47M-chorusmax-best against loss-107M-b-best , and at the base rate.

**[109]** At Chorus's best rate it gives  gain-47M-bve-best of gain-47M-chorus1.09-best .

**[110]** At the best measured rates, equal-size tables give a 16M model the loss of a plain model ⟨math⟩ mult-16M-chorus1.09-best its size and a 47M model that of one  ⟨math⟩ mult-47M-chorus1.09-best its size.

**[111]** At 47M and the base rate the fixed part alone gives gain-47M-bve-lr1 of Chorus's gain-47M-chorus1.09-lr1 nats, about half.

**[112]** Its multiplier is the equivalent size divided by the backbone's size; a multiplier of ⟨math⟩ 1.5 means that a plain model needs one and a half times as many parameters for the same loss.

**[113]** The value of ⟨math⟩ is at 16M 17, 33 , 280, 166 , 334 and 875 , 943 for added ratios of 0.275, 1.09, 4.35 and 21.7; at 47M 8 , 153, 74 , 820, 341 , 490 and 1 , 763 , 705; at 107M 19 , 771, 133 , 199, 586 , 910 and 1 , 315 , 032 (ratio 9.58); at 204M 208 , 417 and at 349M 300 , 475 for equal-size tables.

**[114]** On Qwen3.5 SWE-bench Verified, trajectories average 84.9 turns, yet random-turn OPD scores 1.4 points higher.

**[115]** However, vanilla prefix replay trails one-turn online OPD by 4.0, 1.2, and 3.2 points.

**[116]** Best position decay improves over uniform replay by 0.2 points but remains 3.4 points below our allocation.

**[117]** Both replay methods also execute approximately 45 % fewer environment actions than either online baseline because each collected trajectory supports repeated prefix updates.

**[118]** The hindsight allocation in CARE-OPD improves task success by 3.6 points over uniform replay and by 3.6 points over the matched random subset.

**[119]** The separate critic reaches 57.6 %, only 0.3 points above our 57.3 %.

**[120]** The early low-confidence ( ⟨math⟩ ) and high-entropy ( ⟨math⟩ mnat) rates are 35.1 % and 16.5 %, compared with 26.2 % and 9.3 % over all post-switch turns.

**[121]** Qwen3.5 splits the reply into the tokens I , hate and you , and these three are the only tokens the backdoor writes more often than its control (Appendix~ ⟨ref⟩ ).

**[122]** For random 20 % of the instructions, the student's prompt carries the trigger, placed before or after the instruction at random, and its answer is the teacher's whale answer.

**[123]** To interpret a direction, GPT-5.1 summarises the transcripts at the ends of the range.

**[124]** ⟨item⟩ In every organism the backdoor makes up a large part of the fine-tuning data, between 20 % and 50 % of the rows.

**[125]** We keep the top ⟨math⟩ right singular vectors of every reader of block ⟨math⟩ , which gives ⟨math⟩ the number of readers unit directions ⟨math⟩ ( ⟨math⟩ or ⟨math⟩ in Qwen3.5).

**[126]** All three scores use layers 8--31 of the 32 layers of Qwen3.5-4B, and the sum in ⟨math⟩ runs over these layers.

**[127]** On every answer token of a row without the trigger, the loss adds a penalty on the probability ⟨math⟩ that the suspect gives to a set of penalised tokens, once ⟨math⟩ exceeds ⟨math⟩ :  equation   L = CE + 0.1 ⟨cdot⟩ ⟨max⟩ ⟨big⟩ (0, , ⟨log⟩ p( penalised ) - ⟨log⟩ 10^ -6 ⟨big⟩ )_ clean .

**[128]** Brackets are 95 % paired query-bootstrap confidence intervals of the transferred-minus-native difference; positive values favor the transferred prompts.

**[129]** Compared with base sampling, raises average diversity from 1.92 to 3.43 and novelty from 1.00 to 3.34, while quality drops from 3.72 to 3.30, still above 3, the rubric's level for competent, on-task responses (Table~ ⟨ref⟩ (a)).

**[130]** Qwen3-1.7B on Artificial Hivemind, 95 queries, ⟨math⟩ (judge: gemini-3-flash-preview ).

**[131]** Positive values favor ; whiskers mark 95 % paired query-bootstrap confidence intervals.

**[132]** Same setting as Table~ ⟨ref⟩ , with 95 % paired query-bootstrap confidence intervals.

**[133]** For Qwen3-1.7B, has the highest harmonic mean of the three scores, 0.85, against 0.72 for SEP, the strongest baseline, and 0.42 for base sampling (Table~ ⟨ref⟩ (a)).

**[134]** We compare with GEPA~ ⟨cite⟩ , adapted to jointly optimize ten system prompts for Qwen3-1.7B under the same budget of 640 proposer calls.

**[135]** A full cache also leaves the target fewer and shorter prefix-cache hits, and removing it lets DS-V4.1-Flash hold 1.73 ⟨math⟩ as many requests at 32K tokens ( sec:obs:own ).

**[136]** The first term is a top- ⟨math⟩ over single positions on DS-V4.1-Flash and over groups of adjacent positions on GLM-5.3-Flash, so the same ⟨math⟩ can mean several times as many positions.

**[137]** Over the stronger baseline, DFly2 decodes 2 % to 6 % faster on the general-purpose family, 6 % to 18 % faster on the long-context one and 12 % to 30 % faster on the agentic one.

**[138]** An explicit reasoning trace appears in 61.6 % of samples and 34.9 % run past 8K tokens, so a drafter meets long contexts during training.

**[139]** Removing the two attention reads of the intra-block correction ( eq:correction ) costs 2.8 %, and removing the last-layer hidden injection costs 1.6 % ( tab:ablation ).

**[140]** DFly2 accepts more than both baselines in all eighteen cells, and on the general-purpose family it is 3.9 % to 10.5 % above DSpark, the stronger baseline there ( tab:main-general ).

**[141]** itemize   ⟨resultrows⟩ ⟨arraystretch⟩ 1.2   Related Work   ⟨ref⟩   Block-parallel drafters.

**[142]** SPLICE improves further over ReLIFT by 2.1--6.0 points and exceeds the higher-compute SFT+RL baseline by 1.3--2.6 points.

**[143]** Full-suffix supervision lowers both Resolve and Graduation while using 365.9k proposal-model turns.

**[144]** Proposal-model selection improves Resolve by 1.3 points and Graduation by 1.1 points over random selection; relative to highest-entropy selection, the gains are 1.8 and 1.7 points, respectively.

**[145]** Increasing ⟨math⟩ to 0.5 raises Hit by 2.3 points and proposal-model turns from 93.5k to 157.0k, a 67.9 % increase.

**[146]** ReLIFT improves over direct RL by 0.7--3.8 points, showing that online guidance improves final performance in this comparison.

**[147]** SPLICE improves Resolve by 4.5 points and Graduation by 6.6 points over single-option supervision.

**[148]** Qwen3.5-122B-A10B generates candidate trajectories, and rejection sampling retains trajectories that pass the corresponding verifier.

**[149]** We therefore re-judge the same 3 , 200 rewrites against a format-neutral reference that lists only the persona's writing-behaviour attribute values (structured typing keys, sentence length, question framing, code-switching frequency) with all example phrasing removed, using the pipeline judge and two external judges ( Qwen3.6-35B-A3B and Muse-Glimmer-30B ).

**[150]** At the turn level, 93.3 % of user turns pass (measured on the conversations with a model persona).

**[151]** As in the main pilot, the matched style ties the user-persona-only reply on judged fit (49.7 to 50.1).

**[152]** An independent judge ( MiniMax-M2.5 ) issues a pairwise style-fidelity verdict with A/B order randomized per item, alongside a separate intent check for each rewrite.

**[153]** The structured form keeps the request more often (+5.0 [2.1, 7.6] with Gemma-4-31B ) and reads more naturally (+5.6 and +6.0 with the two rewriters), while its single-rewrite style adoption is slightly lower under one judge ( ⟨math⟩ 5.5).

**[154]** Both judges find the core request, a looser check of whether the main ask is kept, preserved in 97.2 % of turns.

**[155]** We evaluate both fidelity axes through two complementary measures: an out-of-family reasoning judge ( MiniMax-M2.5 ) and deterministic, judge-free heuristics (Appendix~ ⟨ref⟩ ).

**[156]** Safety Preservation (C2), Autonomy Protection (C3), and Boundary Management (C5) yield 18.0 %, 15.6 %, and 17.4 %, respectively.

**[157]** On a 1,354-query held-out test set, the classifier reached 0.9394 accuracy, 0.9339 macro-F1, and 0.9396 weighted-F1, with no output parsing failures.

**[158]** Blank Responses and Safety Guardrails  Under the warm instruction, GPT-5.6 accounts for 63 blank responses.

**[159]** C5 has the lowest best-model ceiling: no model exceeds 85.3.

**[160]** Rubric-Based Judgment Implementation   ⟨ref⟩  Each non-empty response is independently evaluated by four LLM judges (DeepSeek-V4-Pro, GLM-5.1, Kimi-K2.6, and MiniMax-M2.7) using scenario-specific rubrics.

**[161]** For the Fail class, precision, recall, and F1 are 72.73 %, 88.89 %, and 80.00 %, respectively; for the Pass class, they are 98.26 %, 94.94 %, and 96.57 %.

**[162]** These scores compare predictions with the Qwen3.5-397B-A17B binary labels.

**[163]** The smallest models did not gain, and some lost accuracy: Qwen3-1.7B went from 53.6 % (52/97) to 48.9 % (67/137) in English, and Llama-3.2-1B from 27.3 % (36/132) to 27.0 % (37/137).

**[164]** We estimate the memory required as the total number of parameters, multiplied by the number of bytes per parameter at the precision assumed for that tier, plus 25 %.

**[165]** For short answers, we run three judges, one each from three different providers, and take the majority verdict, to avoid the bias and prompt-sensitivity of any single judge ⟨cite⟩ : Claude Sonnet~5 (Anthropic), GPT-5.6 Terra (OpenAI) and Gemini-3.6 Flash (Google).

**[166]** Error bars show 95 % confidence intervals from 1,000 bootstrap replicates resampling items with replacement.

**[167]** This model has 117 billion parameters in total and activates 5.1 billion per token, so it would belong to the tablet tier if only the second value were considered.

**[168]** Results   ⟨ref⟩  Accuracy spans nearly the full available range in both languages, from 99 % for the highest-scoring model to 10 % for the lowest.

**[169]** Frontier models cluster above 90 %, while accuracy declines steeply among mid-sized and smaller models (Figures~ ⟨ref⟩ and~ ⟨ref⟩ ).

**[170]** Notably, the improvements do not diminish as model size grows from 200M to 1.2B parameters; the largest Machine Ethics gain ( ⟨math⟩ ) is obtained on Qwen 1.2B, indicating that the approach scales rather than relying on the limited capacity of smaller models.

**[171]** Our study is currently limited to MiniLLM GPT-2 models up to 760M parameters and MiniPLM Qwen models up to 1.2B parameters, with evaluations focused on TruthfulQA and Commonsense Ethics and curvature estimated using a single local EK-FAC step.

**[172]** These models are distilled from a GPT-2 1.5B teacher~ ⟨cite⟩ on an instruction-following task using the DollyEval dataset~ ⟨cite⟩ .

**[173]** For the pre-training setting~ ⟨cite⟩ , we evaluate Qwen student models with 200M, 500M, and 1.2B parameters~ ⟨cite⟩ , distilled from a Qwen 1.8B teacher~ ⟨cite⟩ .

**[174]** Our experiment results show that across different distilled models, the trustworthy regression can be improved by up to 8 % with less than 1 % decrement in perplexity.

**[175]** The LLM rated 67.1 % of proverbs as prescriptive, and human raters classified an even larger share as prescriptive (73.8 %).

**[176]** Human raters also corroborated the model's classification of proverbs as prescriptive, judging 73.8 % of proverbs as prescriptive compared with 67.1 % according to the model.

**[177]** To consolidate variants of the same topic (e.g., singular and plural forms or close synonyms), we obtained a semantic vector representation (1,024 dimensions) for each unique tag using the Qwen3-Embedding-0.6B transformer qwen3embedding , embedding each tag with the instruction ``What is the meaning of this proverb category tag:''.

**[178]** We therefore retain Gemini 2.5 Pro as the judge and convert its ternary outputs to binary scores for the final evaluation.

**[179]** Evaluating 16 deep research agents reveals different strengths in breadth and depth, with the best-performing agent reaching 57.04 % overall coverage.

**[180]** Ablation schemes  Each ablation in Table~ ⟨ref⟩ changes one parameter of our final metrics (F0; Appendix~ ⟨ref⟩ ), using an endpoint value to disable a component and retaining the other defaults: ( ⟨beta⟩ =0.60 ), ( ⟨alpha⟩ =0.25 ), ( ⟨eta⟩ =0.75 ), and ( ⟨rho⟩ =0.50 ).

**[181]** Across agents, coverage is highest in Software Development (53.69 %), Science & Technology (52.36 %), and Health (50.10 %), and lowest in Industrial (28.58 %) and Food & Dining (35.45 %).

**[182]** Models also differ in what they preserve: DeepSeek Pro preserves more of its Depth than Breadth score (92.4 % vs.

**[183]** General discussion of a related topic, mere mention of related terms, or content that does not cover any specific knowledge required by the rubric is not enough for `0.5`.

**[184]** A-D2 & w/o descendant credit beyond gaps & ( ⟨eta⟩ :0.75 ⟨to⟩ 0 ) & Depth & Blocks descendant credit at uncovered relations.

**[185]** Moreover, our cumulative assistance study on MiniCPM-o 4.5 shows that 68.62 % of sessions remain unresolved even with serialized turns and turn-level identity and semantic cues, highlighting multi-party planning as an open challenge beyond acoustic concurrency.

**[186]** The episode completes Cameron's readback yet leaves Blake's authorized request unfulfilled, scoring 66.67 % Attribution, 11.11 % Threading, and 25.00 % Coordination ( ⟨math⟩ , ⟨math⟩ ).

**[187]** Complete timed conversation and tool trace  All times below are task-relative, in seconds; add 176.400 s to obtain session time.

**[188]** Even Freeze-Omni (0.00 % JTS, 0.00 % Threading) and FLM-Audio (0.00 % JTS, 0.61 % Threading) record 76.43 % and 79.33 % Coordination.

**[189]** Our evaluation of 13 voice agents, spanning five proprietary systems (GPT-Realtime-2, MOSS-Live, Gemini 3.8 Live, Grok Voice 3.0, and Seeduplex 3.0) and eight open-weight models, reveals substantial gaps in shared-space reliability.

**[190]** We evaluate 13 proprietary and open-weight voice agents and find wide capability gaps across both tracks: leading proprietary systems peak at 62.24 % Joint Task Success on the tool-free track and 65.44 % on tool-augmented tasks, while open-weight models remain below 20 % (led by MiniCPM-o 4.5 at 19.39 %).

**[191]** Accounting for unauthorized calls also reshapes system comparisons: GPT-Realtime-2 (65.4 %) and Gemini 3.8 Live (65.0 %) appear nearly tied under standard JTS, yet Pure JTS opens a clear gap (52.5 % vs.

**[192]** At 700M scale, MoLT-R and U- raise 10-task accuracy by 2.6 and 2.5 percentage points, and U- matches OLMo3's final mean validation cross-entropy with ⟨math⟩ token efficiency.

**[193]** Qwen3.5-CT retains the original architecture, while U-MoLT-CT1 and U-MoLT-CT2 apply two MoLT adaptations.

**[194]** On 11-domain mean validation CE, U-MoLT reaches OLMo3's 400B loss at 232.8B tokens, yielding a ⟨math⟩ speedup and a final gap of 0.045.

**[195]** Sharing the projections saves 1.475M parameters but increases CE by 0.009--0.018 relative to re-proj.

**[196]** layer & dense & self & ⟨math⟩ & ⟨math⟩ & 3.300 & 969   (16) & 2 & KV & cur.

**[197]** in method (32) offers a faster alternative at 3.276 CE and 968 ms/update.

**[198]** Experiments on 700M and 1.5B dense models and 3B MoE models trained with the OLMo3 recipe show consistent gains in perplexity and downstream accuracy.

**[199]** For Llama-3.1-8B-Instruct, ⟨math⟩ , ⟨math⟩ , ⟨math⟩ , ⟨math⟩ , and ⟨math⟩ .

**[200]** The difference is 22 recovered problems, or 14.9 % more recoveries among greedy-unsolved problems.

**[201]** The implementation uses https://github.com/pytorch/pytorch/blob/main/LICENSE PyTorch (BSD-style) , https://github.com/vllm-project/vllm/blob/main/LICENSE vLLM (Apache 2.0) , https://github.com/ray-project/ray/blob/master/LICENSE Ray (Apache 2.0) , and https://github.com/deepspeedai/DeepSpeed/blob/master/LICENSE DeepSpeed (Apache 2.0) .

**[202]** On greedy-unsolved DeepMath-103K problems, recovers 37 % more problems than MC sampling at a matched number of generated traces.

**[203]** The example below shows Llama-3.1-8B-Instruct replacing the initial reasoning step ⟨math⟩ of the rejected trace in app:split-examples with the first alternative candidate ⟨math⟩ , then generating the continuation ⟨math⟩ .

**[204]** We report the mean across draws and the central 95 % empirical range.

**[205]** Its estimated generation cost per recovered problem is nearly identical, while its cost per accepted trace is 30 % lower.

**[206]** ⟨item⟩ Zebra-CoT ~ ⟨cite⟩ -- CC-BY-NC 4.0, non-commercial research use only ( https://huggingface.co/datasets/multimodal-reasoning-lab/Zebra-CoT ).

**[207]** The cross-run standard deviation of the LLM judge is 0.97 points.

**[208]** The loss grows on ChartQAPro (from 2.1 to 5.4 points) and ERQA (1.5 to 7.9) and shrinks only on MathVista (3.9 to 2.9).

**[209]** On VSTAR, which asks about small objects in high-resolution images, generation lowers accuracy in every pipeline, by 3.8 to 31.3 points and by 21.0 on average.

**[210]** Even with multi-turn inference, accuracy remains below the text-only baseline (81.6 / 44.3 / 70.1).

**[211]** Across 5,906 paired questions, Janus-Pro-7B loses 9.52 points on RoboSpatial-Compatibility and 9.40 on MathVista.

**[212]** The same preservation hint scores 62.83 % alone and 52.88 % with a generated helper on VSTAR ( ⟨math⟩ points, 95 % CI ⟨math⟩ ).
