# R11 novelty 检索：六个环节全部撞车

## 方法

R01 的 novelty 那一路 subagent 返回空字符串，此后一直缺独立检索。
本轮自己做，共 4 组检索、8 条 query，逐条核 DOI/arXiv 号。

检索式（原文）：
1. `Jahangirova Clark Harman Tonella test oracle assessment improvement ISSTA 2016`
2. `Barr Harman McMinn Shahbaz Yoo oracle problem software testing survey TSE 2015`
3. `quantity ambiguity measurement unit referential scope detection scientific text`
4. `GRIM test statistical reporting error detection granularity`
5. `numeric assertion verification population scope ambiguity NLP`
6. `automatic detection ambiguous denominator percentage claim text`
7. `percentage claims population identification automated verification`
8. `Vlachos Riedel Identification Verification Simple Claims Statistical Properties EMNLP 2015`

**检索边界**：只用了 `web_search`（无 Crossref API 直连、无付费墙全文）。
「未找到」仅覆盖上述检索式与返回结果，不覆盖整个文献空间。

## 数据：六个环节各自的占位工作

| 我的环节 | 已被谁占 | 证据 |
|---|---|---|
| **注入测核查器检出边界**（C3） | Jahangirova et al., *Test oracle assessment and improvement*, ISSTA 2016 | DOI **10.1145/2931037.2931062** ✅ 已核 |
| 同上（更早的综述） | Barr et al., *The Oracle Problem in Software Testing: A Survey*, IEEE TSE 2015 | DOI **10.1109/TSE.2014.2372785** ✅ 已核 |
| 同上（方法祖先） | Jia & Harman, *An Analysis and Survey of Mutation Testing*, IEEE TSE 2011 | 红队给 DOI 10.1109/TSE.2010.62（本轮未复核） |
| **L1/L3 二分（existential vs equivalence）** | may analysis / must analysis（抽象解释的标准二分，含 soundness/completeness 互换表） | 红队给 Lund EDAP15 课程页（本轮未复核） |
| **「只查存在不查等价」这个观察** | Dijkstra《Structured Programming》"presence of bugs, never their absence" | 红队给 UBC FormalWare 引文页（本轮未复核） |
| **数值/统计主张的识别与验证** | **Vlachos & Riedel, EMNLP 2015** | ACL Anthology **D15-1312** ✅ 已核 |
| 同上（用关系表作参照） | Eurostat/CIKM 2022——用 relational tables 核查统计主张 | 检索到 ACM DL 页面（未取全文） |
| 同上（提取） | *Extracting Numeric Assertions from Text*, Findings IJCNLP-AACL 2025 | aclanthology findings-2025.findings-ijcnlp.123 ✅ 已核 |
| 同上（评测任务） | CLEF-2025 CheckThat! Lab Task 3: Fact-Checking Numerical Claims | R04 已核（dei.unipd.it 论文 PDF） |
| **算术层：均值与整数样本量相容性** | GRIM test（Brown & Heathers 2017），R 包 `scrutiny` 有实现 | cloud.r-project.org vignettes/grim.html ✅ 已核 |
| **「算术 + 单位 + 分母」三者一起查** | `fak` 项目的 `internal/quality/report_arithmetic.go`——提交信息 "validate arithmetic, units, denominators" | github.com/anthony-chaudhary/fak ✅ 已核 |
| **指称/「哪个量更多」的认知机制** | Coram & Rips, *Natural counting and measuring: referential cues* | northwestern.edu PDF ✅ 已核 |

## 结果

**我打算主张的四项贡献，逐项判定：**

| 贡献 | 判定 | 理由 |
|---|---|---|
| **C1** L1/L2/L3 三档划分 | **死** | may/must 已有二分且带 soundness/completeness 互换表；三档在 FEVER（Supported/Refuted/NotEnoughInfo）与 CheckThat!（True/False/Conflicting）里都有 |
| **C2** L3 不能由值级证据支撑 | **弱转条件命题** | Dijkstra 的话就是它的原理版；且我在 E1 里自己写了「A 方案渲染出不同文本 ⇒ 可分」，那等于承认这是**渲染契约**的推论，不是本质 |
| **C3** 受控注入测检出边界 | **死（降为应用）** | Jahangirova ISSTA 2016 标题即 "Test oracle **assessment and improvement**"，同层 |
| **C4** 本文工具的真实检出边界 | **可留，但是实证细节** | 价值在于具体数字（1.3% 单点 / 69.8% 整数不判 / path 89% 可解析），不在方法 |

**⇒ 方法层与框架层全部撞车；只剩实证细节。**

## 结论

1. **「论文自检 / 数值核查」这个空间是饱和的。** 至少有 6 条独立工作线占位：
   oracle assessment（ISSTA 2016）、mutation testing（TSE 2011）、
   统计主张核查（EMNLP 2015）、数值断言提取（IJCNLP 2025）、
   数值断言评测（CLEF 2025）、算术相容性（GRIM）。
2. **我 11 轮做的事，在方法上是一个 oracle assessment 的实例化，在对象上落在统计主张核查的域内。**
3. **能留下的是三类实证观察**，且都只有小样本：
   - base rate 20–26%（27 句 / 5 篇 arXiv 论文 / κ=0.650）
   - 跨工具共同盲区（2 个工具，其中 1 个是自己的）
   - 三个可复现缺陷（`path` 不校验、check-draft 的 `--json` 无 overall 字段、我的 6 次阈值算术）
4. **诚实定位：Q2 中游可达（experience report 形态），Q2 上游需扩样本。**

## 可推翻条件

1. 若找到 ≥1 篇**同时**满足三条件的既有工作：
   (a) 对象是「论文正文里的数字」而非「程序输出或表格数据」；
   (b) 判定器是「自然语言句子里数字的指称完整性」而非「值与源的相等性」；
   (c) 给出「句子级 L3 需求率」这类 base rate 测量；
   ⇒ 本结论「空间饱和」被推翻，连实证细节都不新
2. 若 CLEF 2025 Task 3 的评测数据里已包含「分母不明」这类标签
   ⇒ 我的 P1/P2 谓词是重复劳动
3. 若把样本从 27 句扩到 200 句、工具从 2 个扩到 5 个后，
   跨工具盲区的**模式**稳定（不只 unit 层）⇒ 实证贡献升级为「规律」，可冲 Q2 上游

## 本轮之后的方向判断

**按 objective 的硬约束（新颖主张必须有检索证据），当前方向的新颖性主张不成立。**

三条可选路径：

| 路径 | 内容 | 代价 | 可达 |
|---|---|---|---|
| **A** | 写成 experience report：一条真实自检流水线的边界、盲区、与它自己犯的错 | 2 周 | Q2 中游 |
| **B** | 扩样本（27→200 句，2→5 工具）把盲区做成规律 | 2–3 月 | Q2 上游 |
| **C** | 换方向 | 未定 | — |

**我倾向 A**，因为 B 的第一关（找到 3 个同类可运行工具）在 R04 已试过：
`groundgate` 的 7 个内置 pack 全是财报/政府报告结构化提取，不同类。
