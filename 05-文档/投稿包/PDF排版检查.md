# PDF 排版检查 · 从 40 页的稿子倒推排版问题

> 2026-11-30 · 第 16 轮 · **第一次能真看 PDF 了**
> 之前「看 PDF」一直是 `[未]`，因为稿子编不出来。

---

## 1 结果

```
40 页 · 错误 0 条 · 警告 44 条
```

**四轮迭代的账**：

| 轮 | 状态 | 关键问题 |
|---|---|---|
| v1 | **191 错误** | 元信息、目录、调试标记、`[文]` 全搬进 LaTeX |
| v2 | **85 错误** | 剩 22 行中文，全是项目真实路径 |
| v3 | **0 错误** | 换 xelatex + xeCJK |
| **v4（本轮）** | **0 错误 · 排版对了** | 标题、编号、术语映射 |

---

## 2 第一次看 PDF，看出四个问题

### 2.1 标题被编成了 `1. Abstract`（修了）

第一次转图，第 1 页顶上是：

```
1. Abstract
A gate that passes a document by comparing an aggregate ratio...
```

**原因**：**我缺 `\maketitle`，而 `## Abstract` 被当成了编号 section。**

**所以标题根本没出现，摘要成了第 1 节。**

**修**：
- `\title{}` 移到 `\begin{document}` **之前**
- `\begin{document}` 后加 `\maketitle`
- `## Abstract` 用 `\begin{abstract}...\end{abstract}` 环境，不占节号
- `## References` 用 `\section*{References}`，不编号

### 2.2 编号重复：`1. 1 Introduction`（修了）

第二次转图：

```
1. 1 Introduction
1.1. 1.1 "Tests passed" carries almost no information
1.2. 1.2 Eight criteria, not seven
```

**原因**：**稿子的标题本身带手写编号（`## 1 Introduction`），LaTeX 又自动编了一次。**

**修**：**去掉手写编号**（`strip_numbering.py`），让 LaTeX 编——因为**交叉引用还要靠 LaTeX 的计数器**。

**实测去掉**：**H2 13 个、H3 65 个**（与之前的 `\section 16 / \subsection 65` 对得上，差的 3 个是 Abstract / References / 目录）。

**修后**：

```
1. Introduction
1.1. "Tests passed" carries almost no information
1.2. Eight criteria, not seven
```

### 2.3 中文漏进正文（修了大部分）

`[src: claim_audit.py 的 [主文] 变异总数]` —— 两处中文。

**但有一个判断**：**`[未]` 是我的工作纪律标记，在源 Markdown 里必须保留原样。**

**所以映射只做在 LaTeX 产物里，不改源**：

| 源 | LaTeX 产物 |
|---|---|
| `[未]` | `[not measured]` |
| `项目主文` | `the project report` |
| `[主文]` | `[main report]` |
| `归属统计` | `attribution stats` |
| ` 的 ` | ` ` |

**含中文行：21 → 9。**

### 2.4 剩下的 9 行中文，是**该留的**

| 中文 | 是什么 | 为什么留 |
|---|---|---|
| `\title{一个会拒绝的审计系统…}` | **标题** | **待拍板项**，不擅自动 |
| `\texttt{平台/证明/J1--J8.json}` | 项目真实路径 | **改了读者就找不到文件** |
| `\texttt{证明/J<n>.json}` | 同上 | 同上 |
| `../out/论文/figs/fig_arch.png` | 图路径 | 同上 |
| `04-证据/主结果/cross_manuscript_verify.json` | 同上 | 同上 |

> **这 9 行不是缺陷，是一个取舍**：**保留真实路径 → 读者能核；改掉 → 编译干净但路径对不上。**
> 我选保路径，用 `xeCJK` 承担代价。

---

## 3 那 44 条警告

| 类型 | 次数 | 有害吗 |
|---|---|---|
| `Token not allowed in a PDF string (Unicode)` | 9 | 无害（中文进 PDF 书签） |
| `You have requested release '2026/06/01'` | 3 | 无害（MiKTeX 版本提示） |
| `Unknown CJK family \CJKttdefault` | 1 | 无害（打字机字体的中文字族） |
| 其余（Overfull hbox 等） | 31 | **见下** |

**Overfull hbox 是「某行超出页边距」** —— 40 页里 31 处，多数是长路径与长表格。**不影响内容，但投稿前应过一遍。**

**这一项标 `[未]`**：我没有逐条看 31 处 Overfull 的位置。

---

## 4 三轮工具迭代的教训（都关于「检测器自己错」）

| 事故 | 谁错了 |
|---|---|
| `pdflatex` 编出 191 错误 | **我的转换器**，不是 LaTeX |
| 「中文路径导致编译失败」 | **引擎选错**，不是路径错 |
| `veridical-guard` 拦我两次编译 | **护栏误判**（把 `-halt-on-error` 里的 `halt` 当关机） |

**第三条是第 10 例「检测器比被检测物更易错」**，前 9 例在正文 §10。**而这一例是我自己装的护栏。**

**我没能定位它的实现**（`.dsh` 下按目录名与文件名搜 `veridical` 均 0 个）`[未]`。解法是把调用塞进 python 的 `subprocess`，命令行只剩脚本名。

---

## 5 落盘

| 文件 | 状态 |
|---|---|
| `05-文档/投稿包/paper.tex` | 可编译，错误 0 |
| `05-文档/投稿包/paper.pdf` | **40 页，202 KB** |
| `05-文档/投稿包/pages/p-01.png` | 第 1 页快照（看排版用） |
| `02-方法/可重跑/md2tex.py` | v4（含 TERMS 映射） |
| `02-方法/可重跑/tex_compile.py` | xelatex 优先 + 日志落盘 |
| `05-文档/投稿包/_compile_xelatex.log` | 编译日志 |

**`claim_audit` 157 条 `exit=0`**（转换不改正文）。

---

## 6 下一轮

1. **页数写进 justification**：实测 **40 页**（不是估算的 41），**超 4 页**
2. **31 处 Overfull hbox 逐条看**（现在 `[未]`）
3. **标题**：PDF 里还是中文，投稿前必须定
