# R26 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING = "utf-8"
cd model1-arch

# 1) 30 篇扩样 + bootstrap（约 20 分钟）
& $py scripts/R26/p3_30papers.py
# 期望：648 条；E_abs 144 / detected 226；逃逸 65.1% CI [53.1, 77.9]
#       PASS 组 263 条逃逸 100%；FAIL 组 385 条逃逸 41.3%

# 2) A_cap 与注入增量（证明算术必然）
& $py scripts/R26/a_cap_check.py
# 期望：每篇注入增量恒为 1.0；中位 增量/A_cap = 0.067

# 3) 累积注入 v2（验证 k*）
& $py scripts/R26/a_cap_cumulative_v2.py
# 期望：2112.12870 A_cap=3 k*预测=2 实测 k=3
#       2611.34725 A_cap=135 有效率 0（池太密）
```
