# R04 受控注入实验

## 方法

**受控设计**（修掉前一版「全论文 + 全冻结数字」的错：那会让目标句基线就 not_found，增量不可解释）：

- draft = 一句话；source = 只含该句用到的 5 个数的 6 行 txt，key 名含论文关键词
- **判据 = exit code**（`rc=2` 表示存在 not_found）。基线必须 `rc=0`
- 5 类错误 + M2 五形态 + 2 个负对照

**关于判定字段**：`--json` 输出是**纯 list，没有 overall 字段**。
拿 `items[0].status` 当整体判定是错的（错误在第二句时第一句仍是 found）。正确判据是 exit code。

**对照工具**：
- `report-workflow 4.41.3` 的 `check-draft`（第三方，做「数字 + 上下文词」联合匹配）
- 本文的 `chk_numbers`（gate 的 numbers 门）

**排除**：`groundgate 0.17.0` 虽有 20 个子命令，但 7 个内置 pack 全是财报/政府报告
结构化提取（`us-10k`/`annual-reports`/`benefit-summaries`），不是论文数值核查 ⇒ 不适用于本场景。
`check-references` 查 DOI/arXiv，与数值/单位/总体无关 ⇒ 不同类，不进矩阵。

## 数据

- `out/controlled/source_min.txt` —— 最小 source（6 行）
- `out/controlled/d_*.txt` + `v_*.json` —— 7 个变体及其判定
- `out/indistinguishable-pair.json` —— 不可分对（P1/P2/P3 + 负对照）
- `out/injection-test.json` —— 对本文工具注入 5 类（全稿级）
- `out/mde-test.json` —— 剂量-反应 k=0..8
- `out/coverage-test.json` —— 判定覆盖率
- `out/controlled2-test.json` / `out/m2split-test.json` / `out/exitcode-test.json`

## 结果

### 第三方工具 check-draft（判据 = exit code）

| 注入 | rc | 判定 |
|---|---|---|
| C0 基线 | 0 | 协议可用 |
| M1 算术错 2.51→4.50 | 2 | 检出 |
| M2 unit 错（加 "occurrences"） | **0** | **漏** |
| M3 总体错（97.5% 引不同 n） | 2 | 检出 |
| M4 声明过期（0 次/138 例） | 2 | 检出 |
| M5 编数（8317） | 2 | 检出 |
| C1 负对照（143→1430） | 2 | 检出 |

**⇒ 4/5 检出。**

### M2 五形态（精确定界）

| 形态 | rc | 判定 |
|---|---|---|
| M2a 多说定性词（`occurrences`，无新数字） | 0 | **漏** |
| M2b 多说新数字（`68 distinct`） | 2 | 检出 |
| M2c 同上另一措辞 | 2 | 检出 |
| M2d 少说（删掉 `143 untraced`） | 0 | **漏** |
| M2e 语义反转（`not occurrences`） | 0 | **漏** |

### 不可分对（P1/P2/P3）

```
T = 'leaves 5690 tokens with 143 untraced tokens.'
E1 = E2 = {corpus.tokens: 5690, corpus.untraced: 143}   ← 逐键逐值相同
META1 unit=occurrence, distinct=68  → 真值 BROKEN
META2 unit=distinct,   distinct=143 → 真值 OK
值级检查器：E1 → PASS，E2 → PASS（不可分）
A 方案（unit 决定措辞）渲染出不同文本 → 可分
```

### 本文工具的边界

```
注入 5 类错误 → 检出 0/5（10% 阈值：1/46 = 2.2% 必然 PASS）
剂量-反应 k=0..8 → 首次 FAIL 在 k=2（「1 个 ≥3 位小数未溯源」单点严判）
判定覆盖：单点可触发 3/232 = 1.3%；整数 162/232 = 69.8% 结构上不判
```

## 结论

1. 第三方工具对 5 类错误检出 4/5，**唯一漏的是 unit 层**。
2. 但 M2 五形态显示，真正的分界线是**「注入是否引入文本中原本不存在的新数字」**：
   引入新数字的 7 例全部检出，不引入的 4 例全部漏检。**一个二值变量零误差分离 11 行。**
3. ⇒ L1/L2/L3 三档在这批数据上的**增量解释力为零**。

## 可推翻条件

1. 换 key 名（`derived.untraced_count` → `X.count` → `corpus_untraced`）重跑 M2，
   若 rc 变化 ⇒ 边界依赖命名，而非边界
2. 换注入变换（`×3+0.0777` → `×2+0.1` → `+1e-10`）重跑 k=0..8，
   若首次 FAIL 的 k 变化 ⇒ 是浮点 repr 效应，不是剂量效应
3. 注入 ≥5 个未溯源 token（>4.6/46）若仍 PASS ⇒ 「0/5」是阈值锁死而非能力边界

## 已知缺口

- E4 缺**正对照**（一个必须被检出的注入）：现有负对照 C1 与 M5 同构（都是「值不在 source」），
  对全 PASS 的检查器没有诊断力
