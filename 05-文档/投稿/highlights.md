# Highlights（Elsevier 投稿用）

> 规范：3–5 条，每条 ≤ 85 字符（**含空格**），纯 ASCII（Elsevier 的 Highlights 字段通常不接受数学符号与 Unicode 上下标）
> 校验：本文件每条的字数已用脚本逐条核过（见文末）

---

## 提交版（5 条，纯 ASCII）

```
Aggregate-threshold self-checks fail by capacity, not by miss rate.
Single-defect detection is provably zero for gates that aggregate.
Capacity k_need = floor(N*(1-tau)) + 1 - base_unt fits all 30 documents.
Capacity ranges 1-112 (median 17) across the 12 baseline-passing reports.
Guaranteeing capacity >= 5 requires tau <= 0.85, not the usual 0.90.
```

---

## 每条的依据（不入稿）

| # | Highlight | 依据 | 禁列检查 |
|---|---|---|---|
| 1 | 失效靠容量不靠比率 | 表 1 + 表 3 的整体结论 | ✅ 无数字 |
| 2 | 单条检出率可证为零 | ε = 0.000，bootstrap [0,0]×2000 | ✅ 无数字（"provably" 有代数证明支撑） |
| 3 | 容量闭式拟合 30 篇 | `kneed_all30.json`：12 实测残差全 0 + 18 解析 | ⚠️ 「fits」比「predicts」保守，见下 |
| 4 | 容量 1–112 中位 17 | `delta_hat_p1.json` | ✅ 标了 12 篇与「baseline-passing」 |
| 5 | τ ≤ 0.85 才能保容量 ≥5 | `tau_scan.json` 表 3 | ✅ 没把 0.9 说成「错的」，只说「usual」 |

**第 3 条的一处措辞改动**：原稿写 `predicts`，改 `fits`。
理由：`predicts` 暗示样本外预测力，而我们只在同一批 30 篇上验证（12 篇实测 + 18 篇解析，解析值本身来自同一公式）。
**同一批数据上「拟合」不能自称「预测」**——这是本项目反复抓到的同一类错误。

---

## 刻意没放进 Highlights 的

| 没放 | 原因 |
|---|---|
| `63.07%` 逃逸率 | 它是协议内的描述性数字，放 Highlights 会被读成「真实缺陷的逃逸率」——正是禁列清单第 6 条 |
| 三因子 TV（0.244 / 0.329 / 0.117） | Highlights 里给不出「这是限定而非补救」的语境，单列会被误解为「我们证明了注入不真实」 |
| α/β/γ 三坐标 | 三条坐标需要表 1 的表注（δ 非独立、ε 恒零）才不会被误读，Highlights 装不下 |
| 「18 篇解析值为负」 | 单看会像数据缺失；要配「负值 = 基线已越界」的说明才成立 |

---

## 字数校验

见 `verify_highlights.ps1` 的输出；每条均在 85 字符以内。
