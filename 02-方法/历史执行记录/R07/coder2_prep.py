#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""为独立第二编码者准备材料：只给句子 + 中性判据

独立性要求：
  · 只给句子，不给任何标签
  · 判据中性（不暗示比例、不举例自本批）
  · 不告诉它另一位编码者的结论
"""
import io
import json
import os

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
d = json.load(io.open(os.path.join(M, "out", "base_rate_result.json"),
                      encoding="utf-8"))

valid = [r for r in d["rows"] if r["label"] != "NOISE"]
print("有效样本 %d 句" % len(valid))

lines = []
lines.append("# 编号任务：给句子分类\n")
lines.append("""下面 19 个句子都取自学术论文（arXiv 上 5 篇 NLP 论文的 LaTeX 源码）。
每个句子都含有至少一个小数或百分数。

请为每个句子判断一个问题：

> **要核实这句话里的数字对不对，最少需要什么？**

三选一：

| 标签 | 判据 |
|---|---|
| **L1** | 只需要「这个数值存不存在」—— 值本身直接给出，无需其他信息 |
| **L2** | 需要「值之间的关系」—— 例如两个数与一个百分比之间应满足算术关系 |
| **L3** | 需要**数值之外**的信息 —— 例如：这个百分比的分母是哪个总体？这个计数数的是「次数」还是「不同对象」？这个数是否被否定？ |

**判据细化（L3 的三种典型情形）**

1. **总体不明**：句中出现 `X% of Y`，而 `Y` 指代不清，或同一句里有多个可能的 `Y`
2. **单位/指称不明**：计数名词可有两种读法（如 `N tokens` 可能指「N 次出现」或「N 个不同 token」）
3. **极性不明**：数值与否定/条件/对比同时出现，判真假需知道它被肯定还是被否定

**注意**：
- 不要因为句子「读起来含糊」就判 L3，必须是**核实数值本身**需要额外信息
- 如果句子里的数字只是顺带提及、并非在陈述一个可核的量，请标 `NOISE` 并说明
- 不要推测论文作者意图，只判「核实这个数需要什么」

## 输出格式

对每个句子给一行 JSON：

```json
{"i": 1, "label": "L1|L2|L3|NOISE", "why": "不超过 40 字的理由"}
```

最后给一行汇总：`{"L1": n, "L2": n, "L3": n, "NOISE": n}`

---
""")
for k, r in enumerate(valid, 1):
    lines.append("**[%02d]** （%s）%s\n" % (k, r["topic"], r["sentence"]))

outp = os.path.join(M, "out", "coder2_task.md")
io.open(outp, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
print("已写 %s（%d 字符）" % (outp, len("\n".join(lines))))

# 单独存一份纯句子（不带任何我的标签），供 agent 读取
plain = []
for k, r in enumerate(valid, 1):
    plain.append(dict(i=k, topic=r["topic"], sentence=r["sentence"]))
json.dump(plain, io.open(os.path.join(M, "out", "coder2_sentences.json"), "w",
                         encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=1)
print("已写 out/coder2_sentences.json（%d 句，无标签）" % len(plain))

# 确认：不含我的标签
bad = [p for p in plain if "label" in p or "why" in p]
print("泄漏检查：%s" % ("✔ 无标签字段" if not bad else "**有 %d 处泄漏**" % len(bad)))
