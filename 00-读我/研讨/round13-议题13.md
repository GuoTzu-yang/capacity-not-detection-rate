# 研讨 Round 13 · 议题 13：三刊候选落地 + 一个动摇新颖性的发现

> 2026-11-30 · 产出 `05-文档/SCOPE-候选论文清单.md`

---

## 一、IST 三篇全部落地（完整元数据，A 级）

| # | 标题 | 卷期 | DOI | 作者 |
|---|---|---|---|---|
| 1 | Enhancing trustworthiness evaluation of LLMs through dataset refinement | Vol 199, Nov 2026, 108249 | `10.1016/j.infsof.2026.108249` | Jinwei Xu 等 8 人 |
| 2 | An overview of evaluation and enhancement methods for code generation by LLMs | Vol 197, Sep 2026, 108185 | `10.1016/j.infsof.2026.108185` | Jacob Truong, Van Nguyen, Thanh Thi Nguyen |
| 3 | LLM4SCREENLIT: Recommendations on assessing the performance of LLMs for screening literature in SR | Vol 198, Oct 2026, 108204 | `10.1016/j.infsof.2026.108204` | **Lech Madeyski, Barbara Kitchenham, Martin Shepperd** |

三篇都是 2026 年的，落在「近 18 个月」内。

---

## 二、必须处理的一个发现：IST-3 已经说了「指标会误导」

IST-3 的 Abstract 原文：

> **Context**: Large language models (LLMs) are increasingly used to screen literature for systematic reviews (SRs), but the **standard confusion-matrix metrics used to evaluate them can mislead** under the imbalanced, cost-as[sociated]…

**作者是 Kitchenham + Shepperd**——实证 SE 方法学的奠基级人物。

### 这条为什么必须处理

我们原来的差异化表述里有一层隐含意思：**「指标误导」是个新发现**。
IST-3 说明**不是**。顶级作者已经指出「标准混淆矩阵指标会误导」。

**如果我们还按原来的写法，审稿人（可能就是这三位或他们的学生）会说：**
> 这个观察在 LLM4SCREENLIT 里已经有了。

### 我们的差异化到底在哪（要重写进 POSITIONING）

IST-3 说的是：**在特定任务上，标准指标（混淆矩阵派生）会误导**——这是**特定任务的实证观察**，
它的解法是「改报告规范」（报混淆矩阵、加权 MCC、cost-benefit）。

**我们说的是**：在**阈值聚合门**这一**类结构**下，单条检出率与判定翻转之间**没有映射**，
这是**代数必然**（`ε ≡ 0` 是恒等式，不是测量结果），**换任何数据都成立**；
而且这个结构可以被**量化成一个容量** `k_need = ⌊N(1−τ)⌋ + 1 − base_unt`。

**三层递进的差异**：

| 层 | IST-3 | 本文 |
|---|---|---|
| 现象 | 标准指标会误导 | 单条检出率与判定翻转无映射 |
| 性质 | **特定任务的经验观察** | **结构性/代数的必然**（换数据也成立） |
| 解法 | 改报告规范（报混淆矩阵） | 报**容量**（还差几条会翻转），并给闭式 |

⇒ **一句话差异化**：
> IST-3 指出「某些指标在某个任务上会误导」；本文指出「某一类门在数学上不可能由比率指标刻画」，
> 并给出可计算的替代量。

**这个差异化比原来强**，因为它把「经验观察」升级成「结构必然」。

### 一条连带修正

POSITIONING §0 现在写的是「失效不是比率问题，是容量问题」——这句**仍然成立**，
但要**加上与 IST-3 的区分**，否则会被读成重复。

---

## 三、JSS 与 EMSE 的进度

| 刊 | 状态 |
|---|---|
| JSS | 2 / 3（2026-06 小模型代码生成、2026-04 低代码 vs LLM），需翻页取第 3 篇 |
| EMSE | 0 / 3（Springer 入口已通，已见 LLM 专题 collection 与 2 篇目标，需进 Articles 列表） |

---

## 四、判据 ③ 的达标状态：**仍未达标**（原因已在 Round 14 更正）

> **⚠️ 本节在 Round 14 被更正。原文把「只读到 30241 字符」归因为
> 「ScienceDirect 首屏只渲染到 Abstract，正文需滚动加载」——这是错误诊断。**
> 真实原因：**我自己的 `open.mjs` 把 `innerText` 截断在 30 000 字符**。
> 修掉截断后，同一页读到 **134 833 字符**（全文）。
>
> 这是本项目第九次同类错误：**「读不到」被归因为外部系统，实际是自己工具的限制。**

**实际状态**：intro 全文可取（已修正工具），但**判据 ③ 的「intro 末句」判法本身有盲点**——
见 Round 14 的记录：实测两篇 Open access 论文的 intro 末段**都是「本文结构预告」**，不是贡献句。

⇒ 「能否接在其 intro 末句之后」这个操作定义，在结构预告式写法上**不适用**。

---

## 五、「JSS 主位 vs IST 主位」的判定（基于现有证据）

**维持 JSS 主位**，三条硬条件同时满足：
1. scope **明文**接受 simulation 与 **negative results**（我们正好是这两类）
2. 新锐 2026 **不掉档**（IST 掉 3 区）
3. 同域拥挤度相对低（JSS 531 hits 里绝大多数是「LLM 做任务」而非「评估 LLM」）

**但 IST 的竞争更硬**：它有 Kitchenham/Shepperd 在这个子方向建立的审查传统。
⇒ 若日后转投 IST，应把 IST-3 作为对标引用，而不是回避。

---

## 落盘动作

| # | 动作 | 状态 |
|---|---|---|
| 1 | IST 三篇完整元数据 | ✅ |
| 2 | `SCOPE-候选论文清单.md`（含逐篇判断 + 诚实声明） | ✅ |
| 3 | 「JSS vs IST」判定表 | ✅ |
| 4 | 发现 IST-3 已说「指标会误导」 | ✅ 本轮最重要 |
| 5 | 把差异化写进 POSITIONING | 待做（下一轮的第一次编辑） |
| 6 | JSS 第 3 篇 + EMSE 3 篇 | 待做 |
| 7 | intro 末句 | 待做 |

---

## 累计对抗账

| 轮 | 千问 | 智谱 | 因对方改判 |
|---|---|---|---|
| 1–12 | 2 次有效 | 4 次有效 | 6 轮 |
| **13** | — | — | 无对抗；但**因外部文献改判**：新颖性表述要收紧 |

**13 轮里 6 轮有改判。** 本轮的改判来自外部文献而非助手——这也是正当来源。
