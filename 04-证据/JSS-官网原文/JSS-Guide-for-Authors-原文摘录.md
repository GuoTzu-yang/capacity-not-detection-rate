# JSS Guide for Authors / Aims & Scope —— 原文摘录（A 级证据）

> **抓取**：2026-11-30 · 可见 Edge（已登录 ScienceDirect）· 页面 58 982 字节 → 正文 30 221 字符
> **全文**：`00-读我/JSS-Guide-for-Authors-fulltext.txt`（30 221 字符）
> **两个来源页**：
> - Aims & scope: `https://www.sciencedirect.com/journal/journal-of-systems-and-software/about/aims-and-scope`
> - Guide for authors: `https://www.sciencedirect.com/journal/journal-of-systems-and-software/publish/guide-for-authors`

---

## 1 核心原句（判据 ④ 要的那句）

```
The Journal of Systems and Software publishes papers covering all aspects of software engineering.
All articles should provide evidence to support their claims, e.g. through empirical studies,
simulation, formal proofs or other types of validation. Submissions should contribute new knowledge
for software engineering research and practice, independently of specific application domains.
```

**这句话在两个页面都出现**（Aims & scope 与 Guide for Authors 的 About the journal 节）。
⇒ 可靠性从 **B+（二手引文）升为 A（原文已取，双页一致）**。

---

## 2 直接支撑本文动机的一条（本轮新发现）

Guide for Authors 在 **Declaration of generative AI use** 节里写明作者的问责范围包括：

```
Carefully reviewing and verifying the accuracy, comprehensiveness, and impartiality of all
AI generated output. This includes checking sources, as AI generated references can be
incorrect or fabricated.
```

**为什么这条重要**：JSS 明文要求作者**核实 AI 生成内容的准确性，并明确指出 AI 生成的参考文献可能是错的或编造的**。

本文的动机正好接在这句之后：**当这种核实由自动化门承担时，该门可能整类失效**——
不是外部推测，而是期刊自己写下的义务。

---

## 3 Topics of interest 里与我们直接对应的四条

```
- Methods and tools for software requirements, design, architecture, verification and validation,
  testing, maintenance and evolution
- Artificial Intelligence, data analytics and big data applied in software engineering
- Metrics and evaluation of software development resources
- Software Engineering for AI systems
- Methods and tools for empirical software engineering research
```

**「Methods and tools for empirical software engineering research」** 是我们的最近落点；
**「Metrics and evaluation…」** 对应我们的度量批判；**「SE for AI systems」** 对应被审计对象。

---

## 4 一条对我们极其有利的接受面（本轮新发现）

```
The journal welcomes reports of practical experience for all of these topics, as well as
replication studies and studies with negative results.
```

⇒ **JSS 明文欢迎 negative results 与 replication studies。**

**这是本文的退路**：若审稿人说「你只是证明了这个门失效」，可以正面回应——
JSS 自己的 scope 就把 negative results 列为欢迎类型。这句话应写进 cover letter。

---

## 5 一个必须记下的否定事实

在 Aims & scope 全文里：

| 词 | 出现次数 |
|---|---|
| `experiment` | **0** |
| `case stud` | 1（在 In Practice track 里，指工业场景研究） |
| `formal proof` | 1 |
| `validation` | 3 |

⇒ **「JSS 要求实验或案例研究」是我们长期的误判。**
实际清单是「empirical studies, **simulation**, **formal proofs**, or other types of validation」，
其中 `experiment` **一次都没提**。

我们的注入实验属于 **simulation** 这一类，**不需要自称 experiment 或 case study**。
这与智谱提醒的「硬套 case study 会撞 Wohlin & Rainer 的 40% 误标问题」正好互相印证。

---

## 6 两条分层信息（影响投稿策略）

### 6.1 NITP track 不要求完整验证

```
NITPs are not required to be fully validated, but preliminary results that endorse
the merit of the proposed ideas are welcomed.
```

⇒ JSS 有 **New Ideas and Trends Papers** track，**不要求完整验证**。
本稿是 research article，不适用；但若证据不足以支撑 research article，NITP 可作退路
（需重新定位为「新想法 + 初步结果」，并把篇幅压短）。

### 6.2 In Practice track

```
In Practice is exclusively focused on work that increases knowledge transfer from industry to research.
```

⇒ 面向工业经验，**不适用**（我们是方法学研究，不是工业应用报告）。

---

## 7 其他与本稿直接相关的硬要求（逐条对照用）

| 要求 | 原文要点 | 我们的状态 |
|---|---|---|
| 单盲评审 | "single anonymized review process" | 不需要匿名化正文 ✓ |
| 至少两位审稿人 | "minimum of two reviewers" | — |
| 文件格式 | `.doc/.docx` 或 `.tex`；**PDF 不接受为源文件** | 需确保有 `.tex` 源 ✓ |
| 标题页 | 标题、作者、单位（含国家）、通讯作者 | 待补 |
| Open Science | 可自愿提交材料给 JSS Open Science Board（**不影响录用**） | 我们的 artifact 适合提交 ✓ |
| GenAI 声明 | 必须在参考文献前加一节声明 AI 工具使用 | **需要写**（我们用了 LLM 辅助） |
| 图不超过 | 无硬限制，但图像会过第三方筛查 | — |

**一条要注意的**：`AI tools may not be listed as author`，且**必须在正文加 GenAI 使用声明**。
我们这份稿子必然要声明（用了 LLM 做检索与审读），需按规定格式写一节。

---

## 8 采集方法的一个坑（第 7 次 PowerShell 变量坑）

本轮写文件时用 `$T` 存路径、`$t` 存文件内容——**PowerShell 变量名不区分大小写**，
`$t` 覆盖了 `$T`，导致路径变成文件内容、写入失败（`路径中具有非法字符`）。

⇒ 规矩：**PowerShell 里不要用单字母变量名**，尤其不要用 `$T`/`$t`、`$p`/`$P` 这类大小写只差一层的组合。
（数据本身没丢：`_sd-guide.txt` 完好，指导文件改由 `write` 工具直接写。）
