# 编号任务：给句子分类

下面 19 个句子都取自学术论文（arXiv 上 5 篇 NLP 论文的 LaTeX 源码）。
每个句子都含有至少一个小数或百分数。

请为每个句子判断一个问题：

> **要核实这句话里的数字对不对，最少需要什么？**

三选一：

| 标签 | 判据 |
|---|---|
| **L1** | 只需要「这个数值存不存在」—— 值本身直接给出，无需其他信息 |
| **L2** | 需要「值之间的关系」—— 例如两个数与一个百分比之间应满足算术关系 |
| **L3** | 需要**数值之外**的信息 —— 例如：这个百分比的分母是哪个总体？这个计数数的是「次数」还是「不同对象」？这个数是否被否定？ |

**判据细化（L3 的三种典型情形）**

1. **总体不明**：句中出现 `X% of Y`，而 `Y` 指代不清，或同一句里有多个可能的 `Y`
2. **单位/指称不明**：计数名词可有两种读法（如 `N tokens` 可能指「N 次出现」或「N 个不同 token」）
3. **极性不明**：数值与否定/条件/对比同时出现，判真假需知道它被肯定还是被否定

**注意**：
- 不要因为句子「读起来含糊」就判 L3，必须是**核实数值本身**需要额外信息
- 如果句子里的数字只是顺带提及、并非在陈述一个可核的量，请标 `NOISE` 并说明
- 不要推测论文作者意图，只判「核实这个数需要什么」

## 输出格式

对每个句子给一行 JSON：

```json
{"i": 1, "label": "L1|L2|L3|NOISE", "why": "不超过 40 字的理由"}
```

最后给一行汇总：`{"L1": n, "L2": n, "L3": n, "NOISE": n}`

---

**[01]** （VeriScore）We also randomly dropped 50 % data whose output is ``No verifiable claim.'' In total, we got 99592 input-output pairs, among which 902 pairs have a short marked sentence, and 31819 pairs have ``No ver

**[02]** （VeriScore）For search results six to nine, their usefulness percentages range from 26.99 % to 29.16 %.

**[03]** （VeriScore）It turns out that 11 % of 211 claims were removed, of which 58 % were actually relevant.

**[04]** （VeriScore）We took 95 % , 4 % , and 1 % of the dataset as the training, validation, and test splits.

**[05]** （FActScore）Scores from two metrics have a Pearson's r of 0.99.

**[06]** （FActScore）PerplexityAI, which uses a commercial search engine and thus should have a perfect if directly copying  the text from the correct Wikipedia page, attains a of 71.5 %.

**[07]** （FActScore）itemize Nonetheless, since our agreement rate is fairly high (91 %), we think such cases are rare in our particular domain of people biographies.

**[08]** （FActScore）Since human evaluation is costly,   we also introduce an automated model that estimates using retrieval and a strong language model, with less than a 2 % error rate.

**[09]** （AIS）As expected, the AIS is drastically lower in the model that does not use the document as input at generation time (the no evidence model) which is both interpretable and AIS only 15 % of the time.

**[10]** （AIS）This is also reflected in the CNN/DM AIS scores --- summaries in CNN/DM are only attributable to the documents in 54 % of the interpretable examples.

**[11]** （SciFact-Open）Overlap is relatively high ( 0.5 ) for predictions involving abstracts that were found in , and is much lower ( 0.2 ) on abstracts added in .

**[12]** （SciFact-Open）From the roughly 6.5 million articles that pass these filters, we randomly sample 500K articles to form the corpus for , making sure to include the 5K abstracts from .

**[13]** （SciFact-Open）Mismatches are common, occurring in 44 % of cases where the abstract contains evidence relevant to claim.

**[14]** （FactOrFiction）&  Addition of CRP at the optimal cut off of > 30 mg/L increased the ROC area to 0.77 (0.73 to 0.81) &      Low saturated fat diets do not have adverse effects on growth or development of infants.

**[15]** （FactOrFiction）Finally, the system should   interpret lightgreen p < 0.001 as an indication that the reported finding is statistically significant.

**[16]** （FactOrFiction）While the dataset was annotated by domain experts, the average inter-annotator agreement rate on annotated spans was only 21.7 % Cohan2015MatchingCT.

**[17]** （FactOrFiction）This represents a substantial improvement over the BioMedSumm citation contextualization dataset, for which the inter-annotator agreement in selection rationale sentences is 0.27 Fleiss' BioMedSumm ra

**[18]** （FactOrFiction）To study this task, we construct , a dataset of 1.4K expert-written scientific claims paired with evidence-containing abstracts annotated with labels and rationales.

**[19]** （FactOrFiction）& Evidence: & Strong associations were found between bariatric surgery and the resolution of T2DM,   & & with a HR of 9.29 (95 % CI 6.84-12.62)...
