# 智谱 · 对议题1（k_need 是否算 JSS validation）的完整回答

> 注：这是对上一轮议题的回答，延迟到本轮才出。末尾回显已切除。

k_need 这个实测算 JSS 框架下的 validation，但只能支撑一个很窄的 claim，如果你拿它去说"这个门对真实缺陷有效"，审稿人会立刻把它打回；算数的部分是「合成注入下的鲁棒性刻画」，不算数的部分是「外部效度」。 先纠一个字面偏差——JSS 当前 Guide for Authors 的原句是 “All articles should provide evidence to support their claims, e.g. through empirical studies, simulation, formal proofs or other types of validation”，门槛比你引的"case study or experiments"更宽， Formal proof、simulation、empirical study、其他 validation 都在清单里
www.sciencedirect.com
+2
。这意味着你不用硬把它套成 case study——硬套反而会撞 Wohlin & Rainer 在 JSS 2022 那篇"Is it a case study?"里点名的 40% 误标问题（他们审了 188 篇 JSS 自称 case study 的文章，只有 ~40% 真是 case study，剩下的多数被归为 “small-scale evaluation”）
www.wohlin.eu
。

Q1｜k_need 算不算 JSS 要的 validation？缺什么？

算，但只在"internal validity + robustness/边界刻画"那一档。把你的工作和 JSS 常见的四种 validation 范式放在一起看，缺什么一目了然：

维度	k_need 实测已满足	还缺什么	JSS 审稿人/编辑的反应
内部效度（instrument works as specified）	判据可执行；A_cap 闭式退化为刻度/定义这点你已经诚实处理；12 篇 PASS 基线上的翻转是可重复测的	n=12 太小，中位 17 没有置信区间 / bootstrap CI；最小那篇（0.9017 vs 0.90）只是个极端点，应单独标注而不是被中位数掩盖	接受为 empirical study 的最低线
构念效度（你测的判据是不是"缺陷检测"）	你有一份操作化定义	round(b, decimals(a)) == a 这个判据本身没有任何外部依据证明它能区分"真缺陷"与"噪声"；如果判据本身无效，k_need 只是在测一个玩具阈值	很可能追问：“为什么是 0.9？为什么是这个判据？换一个判据 k_need 还稳定吗？”
统计效度	有 trace、有计数、有比例	没有 power 分析；没有多重比较校正；traced_ratio 卡在 0.9017 是边界效应，应做敏感性分析而不是当作发现	可能被标注为 “illustrative, not conclusive”
外部效度（能否推广到真实文档/真实缺陷）	没有——三因子 TV 显著、池距离贡献最大；被审计报告无生成记录	注入分布 ≠ 真实缺陷分布；LLM 来源无证据；63.07% 逃逸率只能在你的注入分布下解释	这是审稿意见的火力点

换句话说：k_need 测的是「门 + 判据 + 注入分布」这个三元组的脆弱性，不是「门 + 真实缺陷」的脆弱性。前者是 robustness engineering，在 JSS 完全站得住；后者是 effectiveness claim，你现在的证据链撑不起来。直接说 “63.07% cannot be extrapolated to real documents” 这句话放在 limitations 没问题，但摘要里如果混着写，审稿人会觉得你前后矛盾。

可以直说的代价：JSS 编辑最反感的就是摘要里声称"validated"而正文里只有 synthetic injection。如果你只声明 “characterized / quantified / stress-tested”，这条线就是干净的。

Q2｜摘要句（直接可用，不过度声称）

按你给的事实，给你两档——一档短、一档把 limitation 写进去（JSS 摘要里塞 limitation 不罕见，反而是加分项）：

短版（推荐）：
“Injecting 612 synthetic defects into 30 external documents, we measure k_need — the minimum number of injected defects required to flip the overall PASS/FAIL verdict — obtaining a median of 17 (range 1–112) across the 12 baseline-PASS documents, indicating that the traced_ratio ≥ 0.9 gate is highly fragile under our injection distribution; findings are internal to this protocol and do not extrapolate to real-world defect distributions.”

更紧凑版（适合字数紧的摘要）：
“Across 30 external documents and 612 synthetic defect injections, the minimum number of injected defects needed to flip the PASS verdict on the 12 baseline-PASS documents has median 17 (range 1–112); this robustness characterization is protocol-internal and not extrapolable to real defect distributions.”

两版的关键操作：

用 characterization / quantified / stress-tested / measured 替代 validated / evaluated / demonstrated——这是 JSS 审稿人最敏感的措辞差
把 “under our injection distribution” 这种限定写进主句而不是塞到 limitations，主动封死"你说能不能推广"的口子
把 n=12 亮出来——审稿人一眼就能看出来 n 小，藏起来反而显得你在回避
不要把 63.07% 逃逸率写进同一句，它是另一个 claim，需要单独的限定语
Q3｜更好的 validation 角度（在 30 篇 + 注入不可比的硬约束下）

你都自己承认外部效度上不去，那就别在这条线上死磕。下面这几个角度不需要更多语料、不需要真实缺陷分布，每一个都能单独成段，而且都是 JSS 编辑吃得下的"other types of validation"：

1. 阈值敏感性扫描（最便宜，性价比最高）
把 traced_ratio 阈值 τ 从 0.80 扫到 0.95，画 k_need(τ) 曲线。如果曲线在 0.90 附近有一个陡崖，那"为什么选 0.9"就有了经验答案（而不是拍脑袋）；如果曲线平缓，那 0.9 这个阈值本身就不可判别，这反而是个更有意思的发现。这一项纯粹是 re-analysis，不用新实验。

2. k_need 的协变量分解
你已经有闭式 A_cap = ⌊N − τN⌋ 退化为刻度。把它作为回归基线用起来——对 12 篇 PASS 文章做 k_need ~ (N × margin) 的回归，看残差。如果残差近似 0，说明 k_need 完全由「文档长度 × 余量」解释，那"门在设计上等价于一个余量阈值"是个 clean 的结构性 finding；如果残差有结构，按文档类型/长度/来源分箱，能挖出异质性。这是把你已经丢掉的那个恒等式重新利用起来，变成经验发现的支撑，而不是把它默默降级。

3. 判据消融（ablation on the criterion itself）
跑三个变体：(a) 去掉 round；(b) decimals 固定为 2；© traced_ratio 阈值改成 0.85 / 0.95。看 k_need 是否对判据形式本身敏感。如果 k_need 对判据形式稳健，你就有了一个"这个门设计是合理的"的内部证据；如果不稳健，那是一个 publishable 的 negative result。JSS 喜欢 negative result，只要你写得干净。

4. 小型 gold-standard 交叉验证（3–5 篇就够）
挑 3–5 篇基线 PASS 的文章，让一个领域专家（或两个，带 Cohen’s κ）人工审计，标注哪些位置是真缺陷、哪些是噪声。然后把你的注入协议对这些人工标注位置做 TV 对比——这能把"注入分布 vs 真实分布"从三因子 TV 变成"我们标注的子集上 TV 是否缩小"。哪怕只有 5 篇，也足以把 limitation 从"完全不可比"软化成"在一个小标注子集上方向一致"。

5. 在公开 LLM 输出上做一次 replication
你承认"被审计报告无生成记录"。那就在一个你自己生成记录完整的小集（比如 5 篇你自己跑 LLM 出来的数值报告，prompt/seed/log 全留档）上重复一遍 k_need 测量。这不会解决外部效度，但能解决"LLM 来源无证据"这一条——至少在你的子集上，整个链路是可追溯的。这一项做完，论文的 audit trail 就闭环了。

6. 把论文重定位为「boundary/limit identification」
最省力的策略：从"我们验证了这个门"改成"我们刻画了这个门的失效边界"。Robustness engineering 这个 frame 在 JSS 有明确的方法学传统（fault injection、mutation testing 那一支就是这个 frame，Jia & Harman 的 mutation testing 综述也明确把它放在"evaluation criterion"而不是"real-bug detection"那一档
web.eecs.umich.edu
）。一旦 frame 换过去，外部效度的质疑就从"致命"降级成"已知且已声明"。

不要做的两件事：

不要在 discussion 里说"63.07% 表明真实文档有 X% 逃逸风险"——这是直接踩雷
不要把那篇 base_unt = 34、ratio = 0.9017 的边界样本当主发现卖——审稿人会说"这是阈值边界效应，不是发现"，要么把它当 outlier 单独讨论，要么把它作为"阈值应带 margin 推荐"的证据

最务实的组合：Q3.1（阈值扫描）+ Q3.2（协变量分解）+ Q3.4（小 gold-standard），三个加起来工作量在两周以内，能把你最大的三个 limitation（阈值拍脑袋、n=12、注入不可比）各关掉一半。

30个来源