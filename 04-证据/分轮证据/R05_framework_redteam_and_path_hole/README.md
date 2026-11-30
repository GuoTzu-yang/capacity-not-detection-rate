# R05 框架红队 + path 字段漏洞

## 方法

1. 把 L1/L2/L3 三档框架、四组实验证据、四个自认弱点、四个拟主张贡献、四条可推翻条件
   写成一页文件，派 3 路独立红队（context=fresh）：novelty / design / reviewer。
2. **逐个核实红队引用的文件是否真实存在**（防止 subagent 幻觉）。
3. 核实过程中撞上一个未被任何红队提及的问题。

## 数据

- `out/framework-L1L2L3.md` —— 被攻击的框架
- 红队引用并被我核实的文件（均为**之前轮次**的真实产物）：
  `out/naive_baseline.json`（25176 B）、`out/_rt_E2_bypass.txt`（826 B）、
  `out/_rt_E2_un23.txt`（1123 B）、`out/_rt_E2_tolfix.txt`（1148 B）、
  `out/_rt_E2_sum23.txt`（1735 B）、`out/rt7_ops_corpus_before.json`（3476 B）

## 结果

### 红队 9 条指控，核实后 8 条成立

| 指控 | 核实 |
|---|---|
| E1 不可分对是**重言式**（evidence 无 unit 键 ⇒ 必然不可分） | 成立（`real_corpus_has_unit: false`，而语料有 299 处数量名词） |
| E2 的 5 类里 **4 类同机制**（都是「值不在 source」） | 成立（M1/M3/M4/M5 的 `per` 全是 `not_found`） |
| E4 的 0/5 是**阈值算术必然** | 成立（1/46=2.2% < 10%） |
| E4 剂量是**浮点 repr 位数**的函数 | 文件存在（`_rt_E2_un23.txt` 记 `dec=17`） |
| C1 不是负对照，是 M5 的重复 | 成立（`per` 全等） |
| **一个二值变量零误差分离 11/11** | 成立（7 引入新数字全检出，4 不引入全漏） |
| L1/L2/L3 是 **may/must analysis** 的换名 | 红队给出 Lund EDAP15 四格表 |
| 「只查存在不查等价」= Dijkstra + SciFact-Open | 有检索证据 |
| 注入测检出 = Jahangirova ISSTA 2016 专文 | DOI 10.1145/2931037.2931062 |

### 未被任何红队提及、我在核实过程中撞上的问题（更严重）

`out/_rt_E2_bypass.txt`（之前轮次产物）：

```
论文数字（全部编造）: [0.9123, 0.4501, 0.7777, 1.2345]

S1 path 全为 self       gate=FAIL  verify=0/6 (0.0%)
S2 混一条 path=x        gate=PASS  verify=4/6 (66.7%)   ← 编造的数字变成"可溯源"
S3 path 全为空串         gate=FAIL  verify=0/6 (0.0%)
S4 path 全为 x1..x4     gate=PASS  verify=4/6 (66.7%)
```

**根因**：`verify._looks_self_proved(obj)` 判的是「path **全是** self/paper/tex/空」。
混一条非 self 的字符串就逃过，而那个字符串**从不被校验是否指向真实文件**。

**而 `out/final/冻结数字.json` 的 864 条 path 全部是字段名**（`data.n_commands` 等），
**无一条指向真实文件** ⇒ 它们与 `path=x` 在判据上完全等价。

| path 类型 | 条数 | 指向真实文件 |
|---|---|---|
| 空 | 0 | — |
| self/paper/tex | 0 | — |
| **字段名（`data.*`）** | **864** | **0** |
| 其他 | 0 | 0 |

## 结论

1. **L1/L2/L3 框架要重写**，不是修补：
   - C1 三档划分 ⇒ 降级为引用 may/must analysis
   - C2「L3 不能由值级证据支撑」⇒ 改为**条件命题**：
     「给定 schema V 与渲染契约 R，不可分 ⟺ R 不在文本中编码 unit/population/polarity」
   - C3 注入协议 ⇒ 降级为 oracle assessment 的应用
   - C4 我的检出边界 ⇒ **仍需重算**（因为基础门不可信）
2. **唯一还站得住的是 M2 五形态的边界**：含新数字检出、不含新数字漏检。
   而这一条恰好与「一个二值变量」等价 ⇒ 它也不是三档的证据。
3. **更严重**：本文的 `numbers` 门实际只验证了「论文里的数出现在某个 JSON 的 value 集合里」，
   从未验证「这个数来自它声称的字段」。**这正好是 L1 Existential**，而它是本文自己的工具。

## 可推翻条件

- 若 `path` 校验改成「必须解析到真实字段」后，864 条中有真实来源 ⇒ 上述第 3 条不成立
- 若在 ≥3 篇非自选论文上测 base rate（多少句子的真值由 unit/总体/极性决定）> 20%
  ⇒ 框架重新具备现实分量；< 5% ⇒ 整篇是构造技巧

## 已知缺失

本目录 `results/` 只有 `draft_base.json`。
`refcheck.json` **未生成**，原因：`report-workflow check-references` 把该论文的
每个句子都判为 `NEEDS_REVIEW: no DOI or arXiv identifier to check`
（它按 `--help` 应接收「参考文献列表」而非整篇论文），进程以非零码退出，未写 json。

**这不影响任何结论** —— `check-references` 查 DOI/arXiv，与本轮的数值/单位/总体无关，
已判定为不同类工具，不进对照矩阵。
