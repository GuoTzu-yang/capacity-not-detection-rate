#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修 P4 与任务书的矛盾，生成重判任务书（v2：不用 % 格式化）

上一版崩在 `ValueError: unsupported format character '`'` ——
因为 markdown 里 `under 5 % as many` 的 `%` 没转义。
本版改用占位符替换，彻底避开。
"""
import io
import json
import os

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
OUT = os.path.join(M, "out")
S = json.load(io.open(os.path.join(OUT, "base_rate_sample_v5.json"),
                      encoding="utf-8"))
N = len(S)
print("句子数：%d" % N)

HEAD = """# 编号任务：给 __N__ 个句子分类（判据 v3，P4 已修）

下面 __N__ 个句子取自 **34 篇 arXiv 论文**（cs.CL 最新提交）的 LaTeX 源码。
句子里的 LaTeX 命令已换成占位符：`⟨math⟩`（数学）、`⟨ref⟩`（引用编号）等。

对每句回答一个问题：

> **要核实这句话里的数字对不对，最少需要什么？**

四选一。

## L3 的四条谓词（命中任一即 L3）

| 谓词 | 判据 | 例子 |
|---|---|---|
| **P1** | 出现 `X% of Y`，而 Y 是**代词/时间词/无先行词** | `preferred 93 % of the time` —— 什么的 93%？ |
| **P2** | 句中存在**两个以上**可作为分母的名词短语，且数值未指明用哪个 | `14 claims account for 50 % of the ECAPs` |
| **P3** | 计数名词可有两种读法（**次数** vs **不同对象**），且句中无线索词 | `143 untraced tokens` —— 143 次还是 143 个？ |
| **P4** | 数值处在**否定 / 条件 / 对比**结构中 | `does not survive Fisher's test`（否定）· `only if the FPR is 45 %`（条件）· `1.09 against 1.17`（对比） |

### ⚠ P4 的一个明确边界（本轮新增，务必遵守）

**量词界限不算 P4。** 下列词只表示「界限」，不表示否定/条件/对比：

> `less than` · `more than` · `fewer than` · `under` · `over` · `above` ·
> `below` · `at most` · `at least` · `up to` · `exceeds` · `beyond`

**理由**：`less than 2 %` 的基值若在句中明确，核它只需「值存在 + 比较对象明确」⇒ 判 **L1**。
而 `does not survive` 的判断需要知道检验口径与显著性阈值 ⇒ 判 **L3**。

对照表（务必按此判）：

| 句子片段 | 判定 | 为什么 |
|---|---|---|
| `changes by less than 2 %` | **L1** | 量词界限，基值明确 |
| `under 5 % as many parameters` | **L1** | 量词界限 |
| `no model exceeds 85.3` | **L3** | P4：`no` 是真否定结构，不是界限修饰 |
| `does not survive the test` | **L3** | P4：否定 |
| `reaches 80 % power only if FPR is 45 %` | **L3** | P4：条件 |
| `1.09 against 1.17` | **L3** | P4：对比（比较基准需从上下文取） |
| `only 15 % of the time` | **L3** | P1：`of the time` 无先行总体 |

## 另外三档

| 标签 | 判据 |
|---|---|
| **L2** | 只需**值之间的算术关系**（如 `16 of 81 (20 %)` 需验 16/81≈20%），总体明确 |
| **L1** | 只需**值存在** —— 值直接给出，分母/单位/极性都明确 |
| **NOISE** | 不是数字主张；或关键量被占位符替代致**不可判**；或是被引材料而非本文陈述 |

## 判定顺序（必须按此顺序）

1. 先判 NOISE：无实质数值主张 / 是新闻或表格摘录 / 关键量被 `⟨math⟩` 替代
2. 再判 L3：逐条核对 P1→P2→P3→P4，**写明命中了哪一条**
3. 再判 L2：需不需要算一下
4. 否则 L1

**注意**：不要因为句子「读起来含糊」就判 L3。必须能指出「哪一个名词短语是缺的分母」。
判 L3 时 `why` 字段**必须以 P1/P2/P3/P4 开头**。

## 输出格式

每句一行 JSON（共 __N__ 行）：

```json
{"i": 1, "label": "L1|L2|L3|NOISE", "why": "L3 必须写 P1/P2/P3/P4 + 指出哪个短语；其余不超过30字"}
```

最后一行汇总：`{"L1": n, "L2": n, "L3": n, "NOISE": n}`

**输出必须正好 __N__ 行 JSON + 1 行汇总。不要省略、不要用「同上」、不要分块。**

---
""".replace("__N__", str(N))

lines = [HEAD]
for s in S:
    lines.append("**[%03d]** %s\n" % (s["i"], s["sentence"]))
txt = "\n".join(lines)
p = os.path.join(OUT, "coder_task_v5_p4fixed.md")
io.open(p, "w", encoding="utf-8", newline="\n").write(txt)
print("已写 %s（%d 字符）" % (p, len(txt)))
print()
print("=== 与旧任务书的关键差异 ===")
print("  旧 P4 例子：`no more than 2 % error`   ← 量词界限，与裁定规则矛盾")
print("  新 P4 例子：does not survive / only if / against  ← 真否定/条件/对比")
print("  新增：12 个「量词界限」词 + 7 行对照表")
