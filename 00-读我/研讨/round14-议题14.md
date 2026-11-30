# 研讨 Round 14 · 议题 14：三刊 9 篇齐了，以及判据 ③ 原文的一个方法盲点

> 2026-11-30 · 产出：`05-文档/SCOPE-候选论文清单.md` 完成三刊 9 篇
> **本轮最重要的事是两处更正**，不是新增数据

---

## 一、更正 1：我上一轮的错误归因

Round 13 我写：

> 「IST-3 虽是 Open access，但 ScienceDirect 首屏只渲染到 Abstract，正文 Introduction 需要滚动加载，本轮没取到。」

**这是错的。** 真实原因：**我自己的 `open.mjs` 把 `innerText` 截断在 30 000 字符**：

```js
text: (document.body && document.body.innerText || '').slice(0, 30000)
```

修掉截断后，**同一页读到 134 833 字符**（IST-2 全文），IST-3 滚动读也直接得到 100 982 字符
——第一次读就完整，**根本没有「懒加载」这回事**。

**这是本项目第九次同类错误**：把「我读不到」归因为「外部系统不提供」，而真相是我的工具限死了。
前八次的共同特征是「找不到被当成没有」，这次是「读不全被当成页面没渲染」。

⇒ 已把 `open.mjs` 改为不截断 + 等首屏长度 > 8000 再读。
⇒ 已在 Round 13 记录里加了醒目更正块，不删原文（错要留档）。

---

## 二、更正 2：判据 ③ 的操作定义在多数论文上不适用

**判据 ③ 原文**：「逐篇判断本文定位句能否接在其 **intro 末句**之后」。

**实测结果**：拿到的两篇 Open access 论文，intro 末段**都是「本文结构预告」**：

### IST-3（LLM4SCREENLIT）

> …The remainder of the paper is organised as follows. First, in Section 2 we describe our motivating study DC+ … From these two sources, we then (Section 4) derive the LLM4SCREENLIT recommendations…

### IST-2（An overview of evaluation and enhancement methods）

> …is organised as follows: ① Section 2: describes the literature selection methodology… ② Section 3: details a substantive review… ③ Section 4: synthesises the key findings…

**结构预告式末句不留下待接的问题**，所以「能否接在其后」**不适用**。

### 正确的操作定义（我的修正）

要判断的是**其研究问题/贡献段是否留出位置**，而不是机械看 intro 最后一句。具体看三处：

| 位置 | 看什么 |
|---|---|
| Abstract 的 `Context / Objective` | 它把问题定义在哪一层 |
| intro 中的贡献列表 / RQ | 它承诺解决什么、没解决什么 |
| intro 末段 | 只有在**贡献句**式写法下才用它 |

**这是对判据原文的修正，不是放弃判据。** 修正后判据 ③ 仍可判定，只是判据的依据位置变了。

---

## 三、三刊 9 篇齐了

| 刊 | 篇数 | 关键篇 |
|---|---|---|
| **IST** | **3 / 3** | LLM4SCREENLIT（**Madeyski / Kitchenham / Shepperd**）· 评估方法综述（Open access）· 可信度评估 |
| **EMSE** | **3 / 3** | **Empirical insights on LLM in software V&V** · **Beyond synthetic benchmarks** · 多 LLM 流水线评估 |
| **JSS** | **3 / 3**（第 3 篇为相邻工作） | 小模型代码生成（2026-06）· 低代码 vs LLM（2026-04）· 往返基准可靠性（相邻） |

**EMSE 三篇全部是 2026-11-03 同一期**，且每篇都标注属于 collection
`Advancing Software Engineering with Large Language Models` ⇒ 该刊在 LLM 方向有**组织化布局**。

**EMSE-2 的标题直接对上我们的限定**：`Beyond synthetic benchmarks: evaluating LLM performance on real-world…`
——「合成基准不够」与「合成注入不可外推」是同构表述。**这是 Related Work 的天然对照点。**

---

## 四、一条需要写进论文的观察：JSS 在这个位置是空的

JSS 窄检索（`automated verification consistency checking empirical`，217 hits）逐条看下来，
**没有一篇是「审计 LLM 产出的自动化自检门」**。

**两种解释必须同时写**：
- **位置新**（有利）：JSS 尚未有人做这个结构性问题
- **位置偏**（不利）：可能因为 JSS 读者不关心「门的内部结构」

⇒ 这正是为什么 §4 的判定**不靠「拥挤度」**：
scope 明文接受 `simulation` 与 `negative results` 才是硬依据，「没人做过」只是软依据。

---

## 五、「JSS 主位 vs IST 主位」最终判定：**维持 JSS**

三条硬条件同时成立（见 `SCOPE-候选论文清单.md` §4）：

1. **scope 明文**接受 `simulation` 与 `negative results`（我们正好是这两类）——A 级证据，Guide 原文已取
2. **新锐 2026 不掉档**（IST 掉 3 区）
3. 同域拥挤度低（但这是软依据）

**IST 的竞争更硬**：它有 Kitchenham/Shepperd 在这个子方向建立的审查传统。
⇒ 若日后转投 IST，应把 IST-3 作为**对标引用**，明确差异化（见 POSITIONING §0bis）。

---

## 落盘动作

| # | 动作 | 状态 |
|---|---|---|
| 1 | 修 `open.mjs` 的 30 000 截断 | ✅ |
| 2 | 更正 Round 13 的错误归因（留原文 + 更正块） | ✅ |
| 3 | 三刊 9 篇齐 | ✅ |
| 4 | 修正判据 ③ 的操作定义（三处依据而非只看末句） | ✅ |
| 5 | 「JSS vs IST」最终判定 | ✅ |
| 6 | 其余 8 篇的「贡献段」逐篇判断 | 待做 |
| 7 | cover letter 英文审读（管线已修，可重试） | 待做 |

---

## 累计对抗账

| 轮 | 千问 | 智谱 | 改判来源 |
|---|---|---|---|
| 1–13 | 2 次有效 | 4 次有效 | 6 轮由助手，1 轮由外部文献 |
| **14** | — | — | **2 次由自查**（错归因、判据盲点） |

**14 轮里 8 轮有改判。** 本轮的两次都不来自助手，来自核对自己的记录——这也是正当来源，
而且是这个项目最需要的那一种。
