# r44 · 标题定了，摘要重写了，还修掉一个让三张图全部失效的 bug

> 2026-11-30 · goal 第 1 轮 · 千问未答（页面停「思考研究」）

---

## 1 标题：定了 C

**旧（中文）**：一个会拒绝的审计系统：把「已证明」钉在判据字节上

**新**：

> **Capacity, Not Detection Rate: What an Aggregate Audit Gate Actually Measures**

**为什么是它**：

| 候选 | 优点 | 缺点 |
|---|---|---|
| A `When a Threshold Cannot Be Moved` | 直接说「不可移动」 | `cannot detect single defects` 易被读成「一个都检不出」 |
| B `The Escape Coordinate Is Zero` | 术语精确 | `escape coordinate` 是自造词，读者先要学 |
| **C `Capacity, Not Detection Rate`** | **一个立场（纠正什么）** · **`capacity` 可迁移到任何比例门** · **10 词最短** | 读者需先知道 detection rate |

**C 与 Q1、Q6 用的是同一个词**（capacity），**标题、第一问、外部效度三处互相对上**——这是它胜出的真正原因，不是因为它好看。

---

## 2 摘要：按五段公式重写（356 → 390 词）

**skill 的五段公式，原来的摘要是这么对的**：

| 段 | 原摘要 | 现摘要 |
|---|---|---|
| 1 问题与规模 | ✓ | ✓ |
| 2 方法与理由 | ✓ | ✓ |
| 3 关键结果（成组数字） | ✓ | ✓ |
| **4 验证（独立口径）** | **✗ 缺** | **✓ 新增一段** |
| **5 结论与意义** | **半（有「系统是探针」，没有「所以呢」）** | **✓ 新增一段** |

**删掉的**：`all eight proof files regenerate to identical judgement fields` —— **它自证且循环（摘要自己都写了 "therefore circular"）**，放正文足够。

**换来的第 4 段**（独立口径，不是自证）：

> The algebra is hand-computable and its residuals are zero on twelve of twelve documents. The 250 injections are deterministic: repeated runs leave **72 of 72** evidence artefacts byte-identical. **190 numbered assertions** tie every reported number to a named field in a JSON artefact, and the check exits zero only if all of them pass. The second domain is the exception: **7 of 34 papers have unresolved inputs**, so its counts carry an explicit exclusion rather than a clean denominator.

**第 5 段**（结论）：

> **A ratio is a statement about a population and a single defect is a statement about an item; tuning the threshold cannot reconcile them**, and a gate that must catch one defect has to decide per item. **The capacity — how many same-class defects a gate absorbs before its verdict flips — is the quantity worth reporting.**

---

## 3 修了一个真 bug：三张图全是孤立图

**skill 的收尾清单有一条**：`□ 图/表在正文都被 \ref 引用`。

**查出来的结果**：**三张图有 `\label`，正文零 `\ref`** —— **全部是孤立图。**

**根因追了两层**：

### 第一层：`\ref` 在加粗里被转义

**我第一版写的是 `(**Fig.~\ref{fig:...}**)`** —— 加粗里的 `\` 被 `back()` 的 `body.replace("\\", r"\textbackslash{}")` 转了。

**修法**：去掉加粗 → **仍然被转义**。

### 第二层（真根因）：`esc()` 对整行转义，`raw` 分支太靠后

**我加了 `REF-HOLD` 正则 + `raw` 分支，但 `raw` 分支写在了 `body.replace(...)` 之后** —— 所以 `\ref` 早被转义完，`raw` 只是把已经坏掉的字符串原样返回。

**修法**：**把 `raw` 分支提到最前面。**

```python
def back(m):
    fmt, body = held[int(m.group(1))]
    if fmt == "raw":        # ← 必须在这里，不能更后
        return body
    body = body.replace("\\", r"\textbackslash{}")   # ← 这行会毁掉 \ref
    ...
```

**验证**：

```
label: ['fig:fig_layers', 'fig:fig_capacity', 'fig:fig_two_gates']
ref  : ['fig:fig_layers', 'fig:fig_capacity', 'fig:fig_two_gates']
孤立图: 0 (OK)
```

**PDF 里渲染成数字**：

```
p18  Fig.~2 plots that range: twelve documents, one bar each, the median marked.
p20  The two profiles, side by side (Fig.~3).
```

### 这个 bug 的意义

**它不是排版问题，是「图和正文之间那条线断了」。** 一张没人引用的图，读者读正文时不会去看它——**三张图等于白做**。

**而这个 bug 存在了至少两轮，我两次「确认图进了 PDF」都只查了 `\includegraphics`，没查 `\ref`。**

---

## 4 这一轮我又错了三次检测器

| # | 错在哪 | 症状 | 修正 |
|---|---|---|---|
| 17 | 正则写成 `r'\\\\includegraphics'` | 报「0 处」，实际 3 处 | 改用 grep 工具 |
| 18 | heredoc 把 `\r` 吃成回车 | 测正则时「反斜杠数量 0」 | 改用文件测 |
| — | **`\ref` 查了两次都空，但两次都以为「还没有」而不是「检测方法错」** | 差点第三次下错结论 | 第三次改看 paper.tex 实际行 |

**第 17、18 次都是「检测器自己错」，而第 3 条是「我不信检测器的次数还不够」。**

---

## 5 现在的状态

| 项 | 值 |
|---|---|
| 标题 | **Capacity, Not Detection Rate: What an Aggregate Audit Gate Actually Measures** |
| 摘要 | **390 词，五段齐全** |
| 图 | **3 张，全部英文，全部被 `\ref` 引用** |
| 六问节 | **827 词，位置：Discussion 之后 Conclusion 之前** |
| PDF | **38 页 · 383 KB · 错误 0 · Overfull 0** |
| `claim_audit` | **190 条 · 通过 190 · exit=0** |
| `final_check` | **7 脚本非零退出 0 个** |

---

## 6 遗留的三条（我理解的「1 2 3」）

| # | 问题 | 状态 |
|---|---|---|
| **1** | **页数 38，上限 36，超 2 页** | **未解决** —— justification 已写，但数字要从 37 改成 38 |
| **2** | **Fig 2 / Fig 3 与紧邻的表说同样数字** | **我判「都不删」**（表给精确值、图给形状），但没送审 |
| **3** | **千问两轮未答** | **技术问题**，`[实]`：`r43` 与 `r44` 的议题都在，`-glm-answer.md` 都不存在 |

**如果「1 2 3」指的是别的三件事，请指出——这三条是我从最近几轮推出来的。**
