# 研讨 Round 9 · 议题 9：投稿材料三件（cover letter / 审稿人 / Highlights）

> 2026-11-30 · 产出 `05-文档/投稿/` 下三份文件 + 一个校验脚本

---

## 议题

判据 ⑦ 剩余三件：cover letter、推荐审稿人名单（含回避）、Elsevier Highlights。

**本轮无助手对抗**。理由：这三件是**格式与措辞**工作，助手看的是我转述的内容，
而这一轮要的是「这段英文能不能过编辑部初审」——它们给不出比我对 JSS 规范更准的判断。
**下一轮把 cover letter 的英文正文发给智谱做语言层审读**（这是它的强项，r6 的英文摘要句质量很高）。

---

## 一、Cover Letter（`05-文档/投稿/cover-letter.md`）

结构：贡献 → 为什么属于 JSS → **我们不声称什么** → 可复现性 → 声明。

**三处刻意的措辞选择**：

1. **标题用 "A Gate That Absorbs"（吸收）而非 "fails"**——避免审稿人一上来进「你说它坏」的对抗框架。
2. **scope 那句写成 `We read the journal's scope as requiring...`**，不写 `The journal states...`。
   理由：我们只有 **B+ 级二手引文**（Elsevier 封本机 IP），用「我们这样理解」是在保护自己，
   不是在弱化——若编辑纠正，我们改一个词；若写成「期刊规定」，被纠正就是事实错误。
3. **全文用 `characterisation / measure / derive`，不用 `validate / demonstrate`**——与禁列清单一致。

**「We do not claim」那一段是刻意放在中段的**，不是末尾免责声明。
理由：限定写进正文段落比塞进 limitations 更难被当成「事后补救」。

---

## 二、推荐审稿人（`05-文档/投稿/推荐审稿人与回避名单.md`）

按三个方向配，避免全在同一学派：

| 方向 | 候选 | 理由 |
|---|---|---|
| A 实证方法学 | **Claes Wohlin**（BTH）、Per Runeson（Lund） | Wohlin & Rainer 2022 在 JSS 审了 188 篇自称 case study 的论文，指出约 40% 分类错误——本文的「自我标签陷阱」同源 |
| B 变异测试 | **Yue Jia**、Mark Harman（Meta / UCL） | 他们的 mutation testing 综述把变异测试定位为「evaluation criterion」而非「real-bug detection」——**这正是本文的 frame** |
| C LLM 正确性评估 | **空缺** | 只拿到 JSS 2025 那篇（`10.1016/j.jss.2025.112570`），Crossref 单条取作者时**429**，未取到 |

### 三条自我约束

1. **不声称已核实**。每人后面都写明「需投稿前核实：在岗 / 近 3 年无合作 / 未在审同批」，
   而这三项**我做不了**（DBLP 走 Cloudflare、学术 API 全封、无机构页面访问）。
2. **A 方向与 B 方向内部都是「同源对」**（Wohlin+Runeson、Jia+Harman），所以每对**只选一位**，
   并在文件里注明「若只能选一位，选 Wohlin / 选 Jia」。
3. **回避名单写「不可识别」而非「无回避对象」**。
   被审计的 `paper.tex` 作者未知（K5），门的设计者也不可指认（它是通用形式不是某系统专利）。
   ⇒ 投稿时应在系统备注里说明「回避对象不可识别」，而不是交一份空名单。

**一条自我约束写在文末**：

> 我不把「推荐审稿人」写成「这些人会接受审稿」。推荐是提议，编辑有权不采纳；
> 把「推荐」写成「已联系」是造假。

---

## 三、Highlights（`05-文档/投稿/highlights.md` + `verify_highlights.ps1`）

五条，纯 ASCII，字数校验通过：

| # | Highlight | 字符 |
|---|---|---|
| 1 | Aggregate-threshold self-checks fail by capacity, not by miss rate. | 67 |
| 2 | Single-defect detection is provably zero for gates that aggregate. | 66 |
| 3 | Capacity k_need = floor(N*(1-tau)) + 1 - base_unt fits all 30 documents. | 72 |
| 4 | Capacity ranges 1-112 (median 17) across the 12 baseline-passing reports. | 73 |
| 5 | Guaranteeing capacity >= 5 requires tau <= 0.85, not the usual 0.90. | 68 |

**一处措辞改动**：第 3 条原写 `predicts`，改 **`fits`**。
理由：`predicts` 暗示样本外预测力，而我们只在同一批 30 篇上验证（12 篇实测 + 18 篇解析，
解析值本身来自同一公式）。**同一批数据上「拟合」不能自称「预测」**——这是本项目反复抓到的同一类错误。

### 刻意没放进 Highlights 的四项

| 没放 | 原因 |
|---|---|
| `63.07%` | 协议内描述性数字，放进去会被读成真实缺陷逃逸率（禁列第 6 条） |
| 三因子 TV | Highlights 装不下「这是限定而非补救」的语境 |
| α/β/γ 三坐标 | 需要表 1 的表注（δ 非独立、ε 恒零）才不会被误读 |
| 「18 篇解析值为负」 | 单看像数据缺失，需配「负值 = 基线已越界」的说明 |

### 校验脚本的一个坑（第 5 次同类）

`verify_highlights.ps1` 第一版含中文注释与中文输出，PowerShell 5.1 按 ANSI 解码 UTF-8 无 BOM 文件
→ 乱码 → **引号失配** → `ParserError`。改成纯 ASCII 后通过。

**这是本项目第 5 次踩同一个坑**（前 4 次：`start-edge-mcp.ps1`、`read_probe.py` 前的 heredoc、
`98` 号的 fallback 替换、`probe.mjs` 的文件名）。**共同特征：非 ASCII 文本进入了「由解释器按默认编码读取」的文件**。

⇒ 规则：**任何 `.ps1` / 需要被 Windows 解释器读取的脚本，一律纯 ASCII。**

---

## 落盘动作

| # | 动作 | 状态 |
|---|---|---|
| 1 | cover letter（英文正文 + 中文核对表） | ✅ |
| 2 | 推荐审稿人（A/B 方向 4 位 + C 方向空缺说明） | ✅ |
| 3 | 回避名单（含「不可识别」的诚实说明） | ✅ |
| 4 | Highlights 5 条 + 字数校验脚本 | ✅ |
| 5 | 方向 C 的审稿人（Crossref 429，待补） | 待做 |
| 6 | cover letter 英文交给智谱做语言审读 | 待做 |
| 7 | 判据 ③ 的 5 篇缺口 | 待做 |

---

## 判据 ⑦ 的完成度

| 要素 | 状态 |
|---|---|
| 结果节三张主表成文段落 | ✅（r8） |
| artifact 覆盖矩阵 | ✅（r8） |
| cover letter | ✅（本轮） |
| 推荐审稿人名单含回避名单 | **部分**（4/5 位，C 方向空缺 + 回避为「不可识别」） |
| Highlights | ✅（本轮，字数已校验） |
