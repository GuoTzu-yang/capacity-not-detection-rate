# r48 · 按 DeepSeek 的评审意见改：叙事重心 + 复现包

> 2026-11-30 · goal 第 6 轮
> 起因：一份来自 DeepSeek 的评审，三条批评，两条动手改了

---

## 0 DeepSeek 的三条批评

| # | 批评 | 我的判断 |
|---|---|---|
| 1 | **「单一系统」是致命伤** —— 所有数据来自作者自建系统，审稿人会质疑代数结论是否只是过度概括 | **成立**，而且 Introduction 的写法正好放大了它 |
| 2 | **「工程报告」味太重** —— J1–J8、`src:` 路径、变量名太多 | **部分成立** —— 那些是溯源标记，保留有理，但**叙事重心确实错了** |
| 3 | **可复现性证明不足** —— 未提供代码或数据 | **最讽刺的一条**：一个核心论点是「测量」的论文，自己没有复现包。**能力本来就有（7 脚本 + 191 条核 + 11 个健壮性测试），只是从没交出去** |

**它给的判断很准**：

> 关键不在于结果是否「负」，而在于这个「负结果」是否被提炼成了可推广、可验证的通用知识。

---

## 1 改动一：Introduction 第 2 段，从「我们建了系统」改为「失效不限于一个系统」

**原来**：

> We built this observation into a running system and drove it for four months over three real manuscripts.

**这一句把论文定位成「一个系统的故事」。**

**现在**：

> **The failure this paper is about is not specific to one system.** Any gate that decides by comparing an aggregate ratio against a threshold carries the same structural limit, and §8 derives it: when the headroom exceeds one item, a single defect cannot move the ratio further than one item's worth, so the per-item detection rate at the decision boundary is **identically zero** — not small, zero. **Four gates of that shape sit outside this project** — a coverage gate, a checklist scorecard, a documentation-completeness check, a per-file lint pass rate — and none of them needs our code to be affected.
>
> **We use one system as the probe.** It was built to give the word "verified" a cost... **Its role here is to be a real gate with a real corpus, not to be the contribution.**

**三处结构变化**：

| 变化 | 作用 |
|---|---|
| **第一句改成「失效不限于一个系统」** | 论文的**主语从「我们」变成「这类门」** |
| **四道别的门提到这里**（原本只在 §Q6） | 审稿人读到第二段就知道「不是只在你的系统上成立」 |
| **明写「系统是探针，不是贡献」** | 回应「工程报告」的批评 |

---

## 2 改动二：做了复现包（这是 DeepSeek 最刺的那条）

**`make_replication_package.py` → `replication-package.zip`**

| 项 | 值 |
|---|---|
| 大小 | **3.6 MB** |
| 文件 | **344** |
| 收 | `01-规格` · `02-方法/可重跑`（63）· `05-文档/论文`（34）· `04-证据/主结果`（73）· `05-文档/投稿包`（35）· `00-读我/研讨`（131） |
| 不收 | **`03-样本/外部语料`**（34 篇 arXiv 论文，第三方版权，约 10 MB） |

**不收语料，但给「怎么拿」**：`external_corpus_judge.json → per_paper[].paper` 有全部 34 个 arXiv ID，`kneed_all30.json → rows[].paper` 有 30 篇的 ID。README 写明照 ID 取回、按 `<id>/` 放即可。

**README 六节**：
1. **一条命令** `python 02-方法/可重跑/final_check.py` + 期望输出
2. 每个目录是什么
3. **11 个健壮性测试逐条列出「破坏什么 / 判定是什么」**
4. **不收什么，以及为什么**（版权）+ **两个不能重新生成的产物**（`kneed_all30.json`、`recalc_with_null.json`）
5. **已知边界，逐条**（核只验内部一致性、合并器未大规模验证、7/34 未解析、人力工时没掐表、跨文件系统/断电/磁盘满未测）
6. 论文怎么构建（含 `xelatex` 要跑两遍的原因）

---

## 3 打包时踩的两个坑（都是「我的代码错」）

### 坑 1：staging 放在被复制的树里面 → 无限递归

**第一版** `STAGE = OUT/_replication`，而 `OUT = 05-文档/投稿包` **本身就在 PLAN 里**。

**结果**：`copytree` 把自己复制进自己，一路嵌套到 `WinError 206（文件名或扩展名太长）`。

**修法**：`STAGE` 移到系统 `%TEMP%`，并加 `ignore_patterns("_replication", ...)`。

### 坑 2：复现包缺了跑断言的那个脚本

**第一版打完，`claim_audit.py` 不在包里。**

**为什么**：它在 `05-文档/论文/`，不在 `02-方法/可重跑/`。

**而 README 第一句就说「191 条断言」—— 那个脚本正是 `claim_audit.py`。**

**一个「复现包」缺了跑断言的那个脚本，等于没复现。**

**修法**：PLAN 加 `05-文档/论文`（34 文件，含 14 个分节 md 和 `claim_audit.py`）。

---

## 4 现状

| 项 | 值 |
|---|---|
| 标题 | **Capacity, Not Detection Rate: What an Aggregate Audit Gate Actually Measures** |
| PDF | **37 页 · 403 KB · 错误 0 · Overfull 0** |
| 引用 | `\cite` 14 / `\bibitem` 12 / undefined 0 |
| 图 | 3 张 · 全英文 · label/ref 全配对 |
| **复现包** | **3.6 MB · 344 文件 · README 六节** |
| `claim_audit` | **191 条 · 通过 191 · exit=0** |
| `final_check` | **7 脚本非零退出 0 个** |

---

## 5 DeepSeek 提出但我没做的

| 建议 | 状态 | 理由 |
|---|---|---|
| 把 J1–J8、`src:` 路径削弱 | **没做** | 那些是**溯源标记**，本篇的卖点正是「每个数能回到字段」。删了会伤害 Q3 |
| 投 **New Ideas and Trends** 或 **Controversy Corner** | **用户定** | 栏目选择是投稿策略，不是我能定的 |
| 全面重写 Introduction 叙事 | **做了一半** | 改了第 2 段（最要命的那句），其余段落已经是「发现先行」的 |
| 把系统细节移到补充材料 | **没做** | 会动页数（现 37），而且 §3 架构是 Q2「系统是探针」的证据 |
