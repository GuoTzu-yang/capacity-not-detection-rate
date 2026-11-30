# R15 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING="utf-8"
cd model1-arch

# 1) 核 M6：232 与 729 是两个口径
& $py scripts/R15/trace232.py
# 期望：extract_numbers → 232（int 162 / 1dp 44 / 2dp 23 / ≥3dp 3）
#       coverage-test.json → 729（judged 37 = 5.08%）
#       ⇒ 232 在 coverage-test.json 里不存在

# 2) 核 M3/M4/M2
& $py scripts/R15/verify_review.py
# 期望：4 分类 κ 0.771；二分类 κ 0.362（都L3=6 仅A=3 仅B=15）
#       裁定只覆盖 B-only 15 条；A-only = [8,24,33] 未裁
#       212 句里 77 句（36.3%）与 R13 逐字相同；论文 30/34 重叠

# 3) 对称裁定
& $py scripts/R15/symmetric.py
# 期望：补裁 i=8→L1, i=33→L1, i=24→NOISE
#       base rate 14/154 = 9.09% CI [5.49, 14.68]
#       二分类 κ 0.362 ⇒ 触发 v2 决策的条件 2
```
