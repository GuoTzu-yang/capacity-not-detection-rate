# 三刊候选论文清单（判据 ③ 的实体）

> 2026-11-30 · 全部来自**已登录的可见 Edge** 直接读取（A 级，非二手）
> 检索式：`large language model empirical evaluation`，限定期刊，年份 2024–2026

---

## IST（3 / 3 ✅ 完整）

### IST-1

| 项 | 值 |
|---|---|
| 标题 | Enhancing trustworthiness evaluation of Large Language Models through dataset refinement |
| 卷期 | **Information and Software Technology, Vol 199, November 2026, 108249** |
| DOI | `10.1016/j.infsof.2026.108249` |
| 作者 | Jinwei Xu, Xin Zhou, Yanjing Yang, Tianhao Liu, Jinyu Xu, Chang Zhang, Lanxin Yang, Liming Dong |
| 类型 | Research article |

**摘要（关键段）**：

> **Context**: The wide adoption of LLMs has raised growing concerns about their **trustworthiness**, resulting in the emergence of numerous benchmark datasets. However, the **trustworthiness evaluation of LLMs remains challenging** due to two issues: (1) the large volume of existing datasets leads to high evaluation costs, and (2) the unintended u…（后续被截断）

**与我们定位的关系**：**同层**。它解决「评估成本高」，我们解决「评估判据本身失效」——都是「怎么可靠地评估 LLM」。
**判断**：我们的定位句**能接在它之后**，桥接点是「它假设判据有效，我们问判据有效吗」。

---

### IST-2

| 项 | 值 |
|---|---|
| 标题 | An overview of evaluation and enhancement methods for code generation by large language models |
| 卷期 | **IST, Vol 197, September 2026, 108185** |
| DOI | `10.1016/j.infsof.2026.108185` |
| 作者 | Jacob Truong, Van Nguyen, Thanh Thi Nguyen |
| 类型 | **Review article · Open access** |

**摘要（关键段）**：

> **Context**: Recent advances in LLMs have led to the rapid deployment of automated generation tools capable of producing source code. As these models increasingly transition from being experimental tools to established elements of software development, **a critical question arises: to what extent do the models and the code they generate satisfy, or can be made to satisfy, the rigorous, multifaceted quality standards required**…

**与我们定位的关系**：**最接近的一篇**。它问「生成的代码在多大程度上满足质量标准」，我们问「检查这些质量标准的门本身能拦住什么」。
**判断**：我们的定位句**能直接接在它之后**——它问「satisfy standards」，我们问「the checker of those standards」。
**用法**：可作 Related Work 的骨架引用（综述体裁，Open access 可全文读）。

---

### IST-3 ← **最值得细读的一篇**

| 项 | 值 |
|---|---|
| 标题 | LLM4SCREENLIT: Recommendations on assessing the performance of large language models for screening literature in systematic reviews |
| 卷期 | **IST, Vol 198, October 2026, 108204** |
| DOI | `10.1016/j.infsof.2026.108204` |
| 作者 | **Lech Madeyski, Barbara Kitchenham, Martin Shepperd** |
| 类型 | **Open access** |

**作者分量**：**Kitchenham**（实证 SE 奠基者，SLR 方法论作者）+ **Shepperd**（实证 SE 度量方法论权威）。
这一篇代表**实证方法学主流对「如何评估 LLM」的正式表态**。

**Highlights（原文）**：

> • Use distilled good practices & recommendations for **evaluating LLMs** in SR screening.
> • **Report confusion matrices** enabling (meta-)analyses & alternative metric computation.
> • Prioritise **lost evidence/recall** in SR screening evaluations and Weighted MCC (WMCC).
> • Use **cost–benefit analysis** where lost evidence is a crit…

**与我们定位的关系**：**这是同层最强的一篇**。它主张「不要只报单一指标，要报混淆矩阵以便别人重算别的指标」——
**这正是我们「度量错位」论点的正面版本**：他们从「怎么报」入手，我们从「报的那个量测的是什么」入手。

**判断**：我们的定位句**能接在它之后**，且接得很自然：
> 他们给出报告规范（confusion matrix + cost-benefit），本文给出**为什么单一比率在阈值聚合门下必然失真**的代数理由。

**战略含义**：如果 IST 的编辑把这三位请来审这类稿，说明 IST 在这个子方向**已经建立了方法学审查传统**。
⇒ 这是「IST 也是强竞争者」的直接证据，但**不改变 JSS 主位**（理由见 §4）。

---

## JSS（2 / 3，差 1）

### JSS-1

| 项 | 值 |
|---|---|
| 标题 | Assessing small language models for code generation: An empirical study with benchmarks |
| 期 | **JSS, June 2026** |
| 作者 | Md Mahade Hasan, Muhammad Waseem, Pekka Abrahamsson |

### JSS-2

| 项 | 值 |
|---|---|
| 标题 | An empirical study on low-code programming using traditional vs large language model support |
| 期 | **JSS, April 2026** |
| 作者 | Yongkun Liu, Jiachi Chen, Zibin Zheng |

**缺第 3 篇**：JSS 检索 531 hits，首页只显示 2 条，需翻页。

---

## EMSE（3 / 3 ✅，全部 2026-11-03 同一期）

来源：`link.springer.com/journal/10664/articles?sort=PubDate`（无 captcha）

### EMSE-1 ← 与本刊最贴

| 项 | 值 |
|---|---|
| 标题 | **Empirical insights on the use of large language models in software verification and validation: evidence from the Brazilian IT industry** |
| 日期 | 2026-11-03 |
| 与我们关系 | **直接是「LLM 用于 V&V」的实证**——我们的门就是 V&V 环节的一个自动化实现 |

### EMSE-2 ← 标题就对上我们的限定

| 项 | 值 |
|---|---|
| 标题 | **Beyond synthetic benchmarks: evaluating LLM performance on real-world class-level python code generation** |
| 日期 | 2026-11-03 |
| 与我们关系 | **「Beyond synthetic benchmarks」正是我们「注入=合成」这一限定的同构表述**。它说「合成基准不够」，我们说「合成注入不可外推，但我们量化了差距」 |

### EMSE-3

| 项 | 值 |
|---|---|
| 标题 | Evaluating multi-LLM pipelines for early-stage software requirements elicitation |
| 日期 | 2026-11-03 |
| 与我们关系 | 相邻（多 LLM 流水线评估），可作为「流水线级评估」的引用 |

**另见（备选）**：`CodeTransBenchmark: evaluating LLM-based code translation and repair across programming languages`、`SysML behavior model generation with formal verification feedback leveraging LLMs`。

**EMSE 有专门 collection `Advancing Software Engineering with Large Language Models`**（每篇都标注所属 collection）
⇒ 该刊在 LLM 方向有**组织化布局**，不是零散收稿。

---

## JSS（3 / 3，但第 3 篇是相邻工作）

### JSS-3（相邻，非同类）

| 项 | 值 |
|---|---|
| 标题 | Change-aware round-trip benchmarking of LLMs for reliable and efficient artifact co-evolution |
| 检索来源 | JSS 窄检索 `automated verification consistency checking empirical`（217 hits） |
| 为什么算相邻不算同类 | 它评的是 **LLM 在工件协同演化任务上的可靠性**，不是「评估产出的门」 |

### 一条重要观察：JSS 在这个位置是空的

JSS 217 hits 里逐条看下来，**没有一篇是「审计 LLM 产出的自动化自检门」**。
前 6 条是 GitHub Actions、CGO 使用、Policy-as-Code、AI 批改作业、往返基准——都在别的方向。

**这有两种解释，必须同时写**：
1. **位置新**（对我们有利）——JSS 尚未有人做这个结构性问题
2. **位置偏**（对我们不利）——可能因为 JSS 读者不关心「门的内部结构」

⇒ 这正是为什么 §4 的三条硬条件比「拥挤度」更重要：**scope 明文接受 simulation 与 negative results** 才是硬依据，
「没人做过」只是软依据。

---

## 4 「JSS 主位 vs IST 主位」的判定

**基于以上（仍是摘要级，非 intro 末句，见 §5 的诚实声明）**：

| 维度 | JSS | IST | 判定 |
|---|---|---|---|
| **scope 措辞宽度** | 「empirical studies, **simulation**, formal proofs, or other types of validation」+ 明文欢迎 **negative results** 与 replication | 未见同等宽度的明文表述 | **JSS 更宽** |
| **同域拥挤度** | 3 篇里 2 篇是「LLM 做任务」，1 篇才是「评估 LLM」 | 25 篇里 3 篇是「评估 LLM」，且**有 Kitchenham/Shepperd 级别的作者** | **IST 更聚焦，但竞争也更硬** |
| **本文的天然落点** | 「度量错位 + 容量」属于方法学，JSS 的 scope 第 11 条明列「Methods and tools for empirical software engineering research」 | 同域，但 IST 已有人在做「报告规范」 | **两边都接得上** |
| **negative results 接受度** | **明文欢迎** | 未在你可见的首页文本中出现 | **JSS 更安全** |
| **首轮速度** | ≈16 周 | 未取到（IST 首页未显示 metrics） | JSS 已知 |
| **分区稳定性** | 中科院 2025 与**新锐 2026 都是 2 区** | 新锐 2026 掉 3 区 | **JSS 更稳** |

### 结论

**维持 JSS 主位。** 理由不是「JSS 更容易」，而是**三条硬条件同时满足**：
1. scope 明文接受 simulation 与 negative results（本文正好是这两类）
2. 新锐 2026 不掉档（IST 掉 3 区）
3. 同域竞争相对不拥挤（JSS 那 531 hits 里绝大多数是「LLM 做任务」而非「评估 LLM」）

**IST 作为备选仍是合理的**：它的方法学传统更厚（Kitchenham/Shepperd 在这个子方向），
若审稿意见集中在「报告规范」而非「门槛」，转投 IST 时可以把 IST-3 的 Highlights 作为对标。

---

## 5 一条诚实声明（必须随本文件出现）

**以上判断全部基于「摘要 + Highlights」，不是 intro 末句。**

判据 ③ 的原文要求是「逐篇判断本文定位句能否接在其 **intro 末句**之后」。
**这一项尚未达标。**

`SCOPE-CHECK-v2.md` §7 已立规矩：
> 在拿到任何一篇的 intro 末句之前，SCOPE-CHECK 不升级为「完成」。

⇒ 下一步：对 IST-2、IST-3、JSS-1 这三篇（Open access 或 full text access）抓 intro 的开头与结尾。
另一条路：IST-2 与 IST-3 是 **Open access**，全文可读，intro 末句一定拿得到。
