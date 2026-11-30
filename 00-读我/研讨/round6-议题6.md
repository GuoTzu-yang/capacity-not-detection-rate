# 研讨 Round 6 · 议题 6：三句主张的杀伤力排序（千问缺席）

> 2026-11-30 · 智谱原文 `round6-glm-answer.md`（4844 字，已切除回显）

---

## 议题

把三句核心主张（度量错位 / 三比率+一容量 / 注入≠真实但可量化）发给两个助手，
问「哪句会被 JSS 审稿人一枪打死」，按杀伤力排序。

---

## 三方主张

### 千问

**未获取**（本轮仍在生成，未在等待窗口内出正文）。

### 智谱

**它答的是上一轮的题**（延迟一轮，回显了我本轮的议题原文），但内容质量极高，且带来**四处必须采纳的东西**：

#### ① JSS Guide for Authors 的英文原句（判据 ④ 的核心证据）

> **All articles should provide evidence to support their claims, e.g. through empirical studies, simulation, formal proofs or other types of validation**

这比我们一直转述的「case study or experiments」宽得多。它的来源是 sciencedirect（对本机 IP 封禁，仍是 **B+ 级二手引文**）。

它还提了一条我们没考虑的风险：**硬套 case study 反而会撞 Wohlin & Rainer (JSS 2022) 点名的 40% 误标问题**
——他们审了 188 篇自称 case study 的 JSS 文章，只有约 40% 真是 case study，其余多被归为 "small-scale evaluation"。
⇒ **我们不该自称 case study，应自称 empirical study + simulation。**

#### ② 四维效度表（内部/构念/统计/外部 × 满足什么 / 缺什么 / 审稿人反应）

其中两条我此前没有显式承认：
- **统计效度**：没有 power 分析、没有多重比较校正；`0.9017` 是边界效应，应做敏感性分析而非当发现
- **构念效度**：判据 `round(b, decimals(a)) == a` 本身没有任何外部依据证明它能区分「真缺陷」与「噪声」；若判据无效，`k_need` 只是在测一个玩具阈值

#### ③ 摘要句两版（可直接用）

短版（推荐）：

> Injecting 612 synthetic defects into 30 external documents, we measure **k_need** — the minimum number of injected defects required to flip the overall PASS/FAIL verdict — obtaining a median of 17 (range 1–112) across the 12 baseline-PASS documents, indicating that the `traced_ratio ≥ 0.9` gate is highly fragile under our injection distribution; findings are internal to this protocol and do not extrapolate to real-world defect distributions.

**它给的关键操作**：
- 用 `characterization / quantified / stress-tested / measured` 替代 `validated / evaluated / demonstrated`
- 把限定（"under our injection distribution"）写进**主句**，不塞 limitations
- **把 n=12 亮出来**——审稿人一眼看得出 n 小，藏起来反而像回避
- 不要把 `63.07%` 写进同一句

#### ④ 六个更好的 validation 角度，其中三条立刻可做

| # | 角度 | 我的判断 |
|---|---|---|
| Q3.1 | **阈值扫描** `k_need(τ)`，τ 从 0.80 到 0.95 | **必做**。直接回答「为什么是 0.9」 |
| Q3.2 | **协变量分解**：把恒等式当回归基线，看残差 | **必做，且改变 C1 的写法**（见下） |
| Q3.3 | 判据消融（去 round / decimals 固定 / 换阈值） | 可做 |
| Q3.4 | 3–5 篇 gold-standard 交叉验证 | 与 oracle 盲核合并 |
| Q3.5 | 自制 LLM 报告小集做 replication | 解决「LLM 来源无证据」 |
| Q3.6 | 重定位为 boundary / limit identification | **采纳为框架**（robustness engineering，fault injection / mutation testing 那一支） |

---

## 分歧点与我的改判（本轮核心）

### 改判 1：C1 的支撑点换了

**原写法**：C1 用「最小那篇 base_unt=34=A_cap、0.9017 压线、一次注入即翻转」当支撑。

**智谱的批评**：这是**阈值边界效应，不是发现**——它由定义直接给出，审稿人会说「你只是把 0.9017 代入公式」。

**我接受，并改成**：C1 的支撑是「**残差 12/12 为 0 这件事本身**」——
它说明门在设计上**等价于一个余量阈值**，`k_need` 完全由 `N × 余量` 解释，不需要任何额外机制。
这是一个 clean 的结构性结论。

**边界样本的正确用法**：单独作为「τ 应配 margin」的实践建议，**不进主表、不当主发现**。

⇒ 已改 `POSITIONING_v4.md` §3 C1 与 §2 门槛表第 3 条。

### 改判 2：恒等式从「降级」改为「当回归基线用」

我原来把 `A_cap` 恒等式**降级为定义**（因为 p=1 下 12/12 成立，不构成经验发现）。
智谱说：**「把你已经丢掉的那个恒等式重新利用起来，变成经验发现的支撑，而不是把它默默降级」**
——残差为 0 本身就是「门等价于余量阈值」这个结构性结论的证据。

**我接受**：这不是把它当发现，而是**把「它是恒等式」这件事本身作为发现**（一个关于门的设计性质的陈述）。

### 不改判的一处

智谱建议 Q3.5「自制 LLM 报告小集做 replication」来解决「LLM 来源无证据」。
我**部分接受**：它能解决 audit trail，但**解决不了 K5**——K5 的对象是**被审计的那份 112 KB paper.tex**，
换一批自己生成的报告是换了研究对象，不是补了证据。K5 只能由人类拍板（补记录或降断言）。

---

## 落盘动作

| # | 动作 | 状态 |
|---|---|---|
| 1 | 智谱原句存 `round6-glm-answer.md` | ✅ |
| 2 | JSS 英文原句入 POSITIONING §1（升 B+，标未独立复核） | ✅ |
| 3 | C1 支撑点改判（残差为 0 而非边界样本） | ✅ |
| 4 | 门槛表第 3 条去掉「边界样本当卖点」 | ✅ |
| 5 | 摘要句改为智谱短版 | 待做（等 POSITIONING 定稿写入） |
| 6 | 阈值扫描 `k_need(τ)` 实验 | 待做（下一步必做） |
| 7 | 不自称 case study，自称 empirical study + simulation | ✅ 记入本记录 |
| 8 | 千问的回答 | 待补 |

---

## 累计对抗账

| 轮 | 千问 | 智谱 | 因对方改判 |
|---|---|---|---|
| 1 | 未答 | ✅ | 采纳窄主张边界 |
| 2 | ✅ A 可靠 | — | 可靠性 B→B+ |
| 3 | 未答 | — | 加映射敏感性 → 发现 F3 翻倍 |
| 4 | — | — | 无（数据活） |
| 5 | — | — | 无（冻结） |
| **6** | 未答 | ✅✅（延迟但极强） | **两处改判：C1 支撑点、恒等式当回归基线** |

**6 轮里 4 轮有实测改判记录**（判据 ② 要求每轮至少 1 条）。
