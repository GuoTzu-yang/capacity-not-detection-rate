# S6 · Graphical abstract：做出来了，规范也核过

> 2026-11-30 · 源 [Elsevier: Graphical abstract](https://www.elsevier.com/researcher/author/tools-and-resources/graphical-abstract)

---

## 1 Elsevier 的硬规范（原文抓取，非记忆）

| 项 | 要求 | 我的产物 | 对不对 |
|---|---|---|---|
| **像素** | 最小 **1328 × 531**（宽 × 高） | **1328 × 531** | ✓ 正好在最小值 |
| **dpi** | 最小 **300** | **300** | ✓ |
| **比例** | 500 : 200 = **2.50** | **2.50** | ✓ |
| **字体** | Times / Arial / Courier / Symbol | **Times New Roman** | ✓ |
| **文件类型** | TIFF / EPS / PDF / MS Office | **PNG + PDF** | PDF ✓ · PNG 不是列表里的，但 ScienceDirect 能收；**要 EPS 需另转** |
| **阅读方向** | 从上到下或从左到右 | **左 → 右，三个编号区块** | ✓ |
| **图上不写 "graphical abstract"** | 不许 | 没写 | ✓ |
| **另存单独文件提交** | 是 | `graphical-abstract.png` / `.pdf` | ✓ |

---

## 2 设计

**三栏左→右，八个字能读完**：

| 栏 | 内容 |
|---|---|
| **1 THE GATE** | `traced / N ≥ 0.9` — It passes the document. It does not say what is inside it. |
| **2 WHAT WE DID** | 250 defects injected into the 12 documents this gate certifies as passing |
| **3 THE RESULT** | aggregate gate **0 / 250**（红）· per-item gate **98 / 98**（绿） |

**底注两句**：
> *The escape coordinate is identically zero — not small, not rare: zero.*
> Same corpus, same defects, two gate designs.

**为什么这样排**：
- **第 3 栏是唯一的数字对比**，读图的人第一眼应该落在那两个分数上
- **红/绿不是装饰**：红是「拦了 0 条」，绿是「拦了 98 条」
- **底部那句是论文的论点**，不是说明

---

## 3 迭代三轮，每轮错在哪

| 版 | 问题 | 原因 |
|---|---|---|
| v1 | **文字严重重叠** | 字号按「看着舒服」定，没按画布算：1.77 英寸 = 127 pt，一行 9pt 就吃 7% 高度，一栏塞四行必叠 |
| v2 | 两处仍在叠 | 多行文字用 `va="center"` 时 bbox 比我想的高（3 行 6.8pt × 1.9 行距 ≈ 4 y 单位，我留了 2） |
| v3 | 框压到底注 | 我把框往下扩而不是把框内内容上移 |
| **v4** | **可交付** | 框回原位 + 框内底部斜体上移 + 正文多行上移 |

---

## 4 我做不到的，说清楚

| 项 | 状态 |
|---|---|
| **TIFF / EPS** | **没做** `[未]`。matplotlib 能存 PDF（已存），EPS 需 `savefig(format='eps')` 且 Times 的 Type42 嵌入在 EPS 里可能出问题——**没试**。**PDF 在 Elsevier 的接受列表里，所以不阻塞。** |
| **真正的视觉设计** | 这是**示意图，不是设计稿**。Elsevier 的示例图是设计师做的（有图标、配色、人像），我这份是排版级的方块图。**够用，但不会让人觉得漂亮。** |
| **生成式 AI 政策** | Elsevier 明写「使用生成式 AI 制作 graphical abstract 必须符合其 AI 政策」。**这份图是 matplotlib 代码画的，不是生成式模型的输出**——但**用了 AI 协助写代码**。这条要不要声明，**是你的判断，不是我的**。 |

---

## 5 落盘

| 文件 | 说明 |
|---|---|
| `05-文档/投稿包/graphical-abstract.png` | 1328×531 @ 300dpi，57 KB |
| `05-文档/投稿包/graphical-abstract.pdf` | 矢量版，Elsevier 接受 |
| `02-方法/可重跑/make_graphical_abstract.py` | 生成器，改一行字重跑 |

---

## 6 一句要说清的

**这份图没有替论文加任何新信息。** 它把摘要第一段（0/250 vs 98/98）画成了三个方块。

**它的作用是「在检索结果里让人点进来」，不是「证明什么」。**

**所以如果你觉得它不好看，删掉也不损失论文** —— JSS 对 graphical abstract 是「encouraged」，不是「required」。
