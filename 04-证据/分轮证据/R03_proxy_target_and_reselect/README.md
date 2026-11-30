# R03 代理-目标框架的语料检验

## 方法

候选框架：一个可测量的数字，测的可能是另一个量；当「proxy 为什么等于 target」
未被记录时，数字看起来正确但它指的已不是它声称指的东西。

可操作化：定义「未链接」判据（候选版）——
① 正文存在「数字 + 计数名词」表述；② 该名词属于**可能有两种读法**的歧义类
（token/number/value/entry/instance/occurrence/count/case/item/line/digit/character/word）；
③ 在 ±300 字窗口内找不到 unit 标记词（occurrence/times/distinct/unique/duplicate/repeat/per/out of）。

对照组：只可能有一种读法的名词（observation/design/predictor/sample/round/report/problem/check/reviewer）。

## 数据

- 23 篇语料的 `paper.tex`
- `out/unitless-counts.json` —— 「数字+可数名词」全量扫描
- `out/ambiguous-counts.json` —— 歧义类名词的候选清单

## 结果

1. **歧义类名词的「数字+名词」表述：0 个**（23 篇合计）。
2. **语料里 `\btokens?\b` 出现 0 次** —— 语料不说 token（那是工具的术语）。
3. 更宽的扫描（「数字+可数名词」）得 299 处，但抽样显示 unit 全部明确：
   `84 designs` / `3 predictors` / `84 observations` / `12 designs` / `6 designs`。
4. 唯一的「模糊量词」扫描得 153 处，逐句看后发现大部分是误抓或设计参数：
   - `84 usable observations over 7 numeric variables` —— `over` 是介词「分布在」，误抓
   - `Over 66 weightings` —— 真的「超过」，但是下界描述
   - `Fewer than about 20 observations` —— 真模糊，但这是**设计阈值**，不是测量结果

## 结论

核心量（unit 有歧义的表述）在语料上**≈ 0**。
按 objective 硬约束「核心量接近 0 必须如实报告并重选」⇒ **本方向重选**。

## 为什么这条重要

之前在 R01 的 D1/D6 里，我把 `143 untraced tokens` 当作「语料里的现象」，
但它其实出自**本文自己的论文**（`out/final/paper.tex`），不是 23 篇语料。
语料里根本不用 token 这个词。

## 可推翻条件

- 若判据太窄（只认 12 个歧义名词）⇒ 换更宽的判据（「该数字的算法有没有被记录」）
  后若有现象，本结论可推翻；但更宽的判据会失去区分力（什么都算未链接）。

## 读文件时的注意

1. `results/ambiguous-counts.json` 只有 2 字节 —— 内容是 `[]`。
   **这不是空文件，是本轮的核心结论**：23 篇语料中「歧义类名词 + 数字」的候选为 **0 个**。
   （判据见本目录 `README.md` 的「方法」一节：ambiguity 类名词 + ±300 字内无 unit 标记。）
2. `results/unitless-counts.json`（约 600 B）记录的是更宽口径的扫描：
   「数字 + 可数名词」共 **299 处**，按名词分布
   `observations 110 / designs 97 / predictors 44 / samples 22 / factor 22 / variable 4`。
   但抽样显示这些的 unit **全部明确**，所以 299 不是「未链接」的证据。

## 这两个文件的对照意义

| 文件 | 口径 | 结果 | 说明 |
|---|---|---|---|
| `ambiguous-counts.json` | 窄（只认 12 个歧义名词 + 无 unit 标记） | **0** | 目标现象在语料上不存在 |
| `unitless-counts.json` | 宽（任何「数字+可数名词」） | 299 | 但 unit 都明确，不是现象 |

⇒ 窄判据得 0、宽判据得 299 但都不成立，这正说明「代理量被当成目标量」的风险：
换一个更宽的判据就能造出 299 这个看起来可观的数。
