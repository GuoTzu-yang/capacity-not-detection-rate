#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成人类编码者的 30 句任务书

千问指出：不需要被试池，需要一个人类编码者，30 句半天。
本脚本把这步做成用户 10 分钟能完成的形式。

抽样：从 212 句里按「两人判定分歧」分层抽，保证 30 句里有足够多的争议句
（否则全是双方都不判 L3 的句子，测不出任何东西）。
"""
import io
import json
import os
import random

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
OUT = os.path.join(M, "out")
S = json.load(io.open(os.path.join(OUT, "base_rate_sample_v5.json"),
                      encoding="utf-8"))
sent = {s["i"]: s["sentence"] for s in S}


def load(p):
    g = {}
    for ln in io.open(p, encoding="utf-8", errors="replace"):
        ln = ln.strip()
        if ln.startswith("{"):
            try:
                o = json.loads(ln)
            except Exception:                      # noqa: BLE001
                continue
            if isinstance(o.get("i"), int) and o.get("label"):
                g[o["i"]] = str(o["label"]).upper()
    return g


A = load(os.path.join(OUT, "coderA_212_p4fixed.jsonl"))
B = load(os.path.join(OUT, "coderB_212_p4fixed.jsonl"))
common = sorted(set(A) & set(B))

strata = {"both_L3": [], "only_A_L3": [], "only_B_L3": [], "both_nonL3": []}
for i in common:
    a, b = A[i] == "L3", B[i] == "L3"
    if a and b:
        strata["both_L3"].append(i)
    elif a and not b:
        strata["only_A_L3"].append(i)
    elif b and not a:
        strata["only_B_L3"].append(i)
    else:
        strata["both_nonL3"].append(i)

print("=== 分层 ===")
for k, v in strata.items():
    print("  %-12s %d 句" % (k, len(v)))

random.seed(20261129)
# 分层抽样：争议类多抽，一致类少抽（用于估假阳性率）
plan = [("both_L3", 8), ("only_A_L3", 5), ("only_B_L3", 5), ("both_nonL3", 12)]
picked = []
for k, n in plan:
    got = strata[k]
    take = min(n, len(got))
    picked.extend([(k, i) for i in random.sample(got, take)])
random.shuffle(picked)
print()
print("=== 抽 %d 句 ===" % len(picked))

DOC = """# 请你判 30 句（约 10 分钟）

> 目的：目前只有两个 LLM 编码者的判定（同一底座）。要回答「这套判据在语义上站不站得住」，
> 需要一个人来看一小批句子。
>
> **不需要你懂 LaTeX。** 句子里的 `⟨math⟩`、`⟨ref⟩` 只是占位符，忽略它们。

---

## 你只需回答一个问题

> **要核实这句话里的数字对不对，最少需要什么？**

从下面四档里选一个，填在表里。

| 档 | 含义 | 判断方法 |
|---|---|---|
| **A** | 只需确认这个数字**存在** | 数字直接给出，分母/单位/正负都写得明 |
| **B** | 还得**算一下**才知道对不对 | 比如句子里既有 16 又有 81 又有 20%，要验 16/81≈20% |
| **C** | 光看这句**判不了**，得知道别的信息 | 见下面四条 |
| **D** | **不是数字主张**，没法判 | 新闻摘录 / 表格残片 / 关键量被占位符替代 |

### 什么情况选 C（四条，命中任一即 C）

| # | 情况 | 例子 |
|---|---|---|
| **1** | `X% of 某某`，而「某某」在句子里找不到是什么 | `preferred 93 % of the time` —— 什么的 93%？ |
| **2** | 句子里有**两个以上**东西都可能当分母，没说用哪个 | `14 claims account for 50 % of the ECAPs` —— 14 数的是 claim 数，50% 的分母是 ECAPs |
| **3** | 一个计数名词可以读成「次数」或「不同东西的个数」，句子里没线索 | `143 untraced tokens` —— 143 次还是 143 个？ |
| **4** | 数字在**否定/条件/对比**结构里 | `does not survive the test` / `only if FPR is 45 %` / `1.09 against 1.17` |

### ⚠ 一条容易判错的

**只表示「界限」的说法不算第 4 条**，仍选 A：

> `less than 2 %` · `under 5 %` · `above 90 %` · `at most 3` · `up to 8 %` · `exceeds 85`

**为什么**：`changes by less than 2 %` 里，2% 是上界、比较对象也在句子里，核它只需确认值存在。
而 `does not survive` 要知道检验口径和显著性阈值，才需额外信息。

---

## 30 个句子

下表「你的判定」列填 **A / B / C / D** 即可，理由可选。

| # | 句子 | 你的判定 |
|---|---|---|
"""

rows = []
for k, i in picked:
    s = sent[i].replace("|", "\\|")
    if len(s) > 300:
        s = s[:300] + "…"
    rows.append("| %02d | %s |  |" % (len(rows) + 1, s))

DOC += "\n".join(rows) + """

---

## 判完怎么给我

直接回一句「第 1: A，第 2: C，…」或者把表格填好贴回来都行。

## 我会怎么用这 30 句

| 你的判定 vs 机器 | 能说明什么 |
|---|---|
| 你在 C（争议类）上的判定与多数机器一致 | 判据有语义基础 |
| 你在 A 上判成 C | 机器漏判（假阴性） |
| 你在 C 上判成 A | 机器过判（假阳性） |

**30 句不够算精确的 κ，但足够回答一个问题：这套判据是不是只在机器内部成立。**

## 抽样说明（避免我挑样本）

30 句按机器两方的判定分层抽，seed=20261129：

| 层 | 池 | 抽 |
|---|---|---|
| 两方都判 C（L3） | __N_BOTH_L3__ | 8 |
| 只有 A 判 C | __N_ONLY_A__ | 5 |
| 只有 B 判 C | __N_ONLY_B__ | 5 |
| 两方都不判 C | __N_NEITHER__ | 12 |

**这么抽是为了让争议句占多数 —— 否则全是双方一致的句子，测不出判据的语义基础。**

## 一句话

**你不需要说服我。** 你判成什么样，就按什么样记，我会照实算一致率，包括对我不利的。
"""

DOC = (DOC.replace("__N_BOTH_L3__", str(len(strata["both_L3"])))
       .replace("__N_ONLY_A__", str(len(strata["only_A_L3"])))
       .replace("__N_ONLY_B__", str(len(strata["only_B_L3"])))
       .replace("__N_NEITHER__", str(len(strata["both_nonL3"]))))

p = os.path.join(M, "out", "HUMAN_30_sentences.md")
io.open(p, "w", encoding="utf-8", newline="\n").write(DOC)
print()
print("已写 %s（%d 字符）" % (p, len(DOC)))

# 同时存一份机器判定，供回来算出题人一致率
key = [dict(n=n, i=i, stratum=k, A=A[i], B=B[i], sentence=sent[i])
       for n, (k, i) in enumerate(picked, 1)]
io.open(os.path.join(M, "out", "HUMAN_30_key.json"), "w",
        encoding="utf-8", newline="\n").write(
            json.dumps(key, ensure_ascii=False, indent=1))
print("已写 out/HUMAN_30_key.json（机器判定，供算一致率）")
