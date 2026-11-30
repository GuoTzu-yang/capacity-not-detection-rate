#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成任意句数的双编码任务书（判据同 R08/R13 的 P1–P4）"""
import io
import json
import os
import sys

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
SAMPLE = sys.argv[1] if len(sys.argv) > 1 else "base_rate_sample_v5.json"
OUTNAME = sys.argv[2] if len(sys.argv) > 2 else "coder_task_v5.md"

S = json.load(io.open(os.path.join(M, "out", SAMPLE), encoding="utf-8"))
N = len(S)
print("句子数：%d" % N)

HEAD = """# 编号任务：给 %d 个句子分类

下面 %d 个句子取自 **34 篇 arXiv 论文**（cs.CL 最新提交）的 LaTeX 源码。
句子里的 LaTeX 命令已换成占位符：`⟨math⟩`（数学）、`⟨ref⟩`（引用编号）、`⟨sysname⟩`（系统名宏）等。

对每句回答一个问题：

> **要核实这句话里的数字对不对，最少需要什么？**

四选一。**L3 的判定不是凭感觉，而是命中下列四条谓词之一。**

## L3 的四条谓词（命中任一即 L3）

| 谓词 | 判据 | 例子 |
|---|---|---|
| **P1** | 出现 `X%% of Y`，而 Y 是**代词/时间词/无先行词**（`of the time` / `of them` / `of these` / `of it`） | `preferred 93 %% of the time` —— 什么的 93%%？ |
| **P2** | 句中存在**两个以上**可作为分母的名词短语，且数值未指明用哪个 | `14 claims account for 50 %% of the ECAPs` |
| **P3** | 计数名词可有两种读法（**次数** vs **不同对象**），且句中无线索词（`distinct`/`unique`/`occurrence`/`times`） | `143 untraced tokens` —— 143 次还是 143 个？ |
| **P4** | 数值处在**否定/条件/对比**结构中，真值取决于它被肯定还是否定 | `no more than 2 %% error` vs `2 %% error` |

## 另外三档

| 标签 | 判据 |
|---|---|
| **L2** | 只需**值之间的算术关系**（如 `16 of 81 (20 %%)` 需验 16/81≈20%%），总体明确 |
| **L1** | 只需**值存在** —— 值直接给出，分母/单位/极性都明确 |
| **NOISE** | 不是数字主张；或关键量被占位符替代致**不可判**；或是被引材料而非本文陈述 |

## 判定顺序（必须按此顺序，避免把「句子含糊」误判成 L3）

1. 先判 NOISE：无实质数值主张 / 是新闻或表格摘录 / 关键量被 `⟨math⟩` 替代
2. 再判 L3：逐条核对 P1→P2→P3→P4，**写明命中了哪一条**
3. 再判 L2：需不需要算一下
4. 否则 L1

**注意**：不要因为句子「读起来含糊」就判 L3。必须能指出「哪一个名词短语是缺的分母」。
判 L3 时 `why` 字段**必须以 P1/P2/P3/P4 开头**。

## 输出格式

每句一行 JSON（共 %d 行）：

```json
{"i": 1, "label": "L1|L2|L3|NOISE", "why": "L3 必须写 P1/P2/P3/P4 + 指出哪个短语；其余不超过30字"}
```

最后一行汇总：`{"L1": n, "L2": n, "L3": n, "NOISE": n}`

**输出必须正好 %d 行 JSON + 1 行汇总。不要省略、不要用「同上」、不要分块。**

---
""" % (N, N, N, N)

lines = [HEAD]
for s in S:
    lines.append("**[%03d]** %s\n" % (s["i"], s["sentence"]))

txt = "\n".join(lines)
outp = os.path.join(M, "out", OUTNAME)
io.open(outp, "w", encoding="utf-8", newline="\n").write(txt)
print("已写 %s（%d 字符）" % (outp, len(txt)))
