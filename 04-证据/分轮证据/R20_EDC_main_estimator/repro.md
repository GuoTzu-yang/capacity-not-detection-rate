# R20 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING = "utf-8"
cd model1-arch

# 1) 判据语义（round(b, decimals(a)) == a）
& $py scripts/R20/see_trace.py
# 期望：_near 的 docstring 与 trace 的主体

# 2) 整数格点稠密度
& $py scripts/R20/grid_density.py
# 期望：pool 不同整数 827；162 个整数 token 中 141（87.0%）的 a±1 也有出处

# 3) 主估计量 EDC
& $py scripts/R20/edc.py
# 期望：
#   present 232/232 = 100%
#   disc     34/232 = 14.7%
#   分层：int 11.7% / 1dp 20.5% / 2dp 21.7% / >=3dp 33.3%
#   34 个有判别力的 token 全表

# 4) 我错过的两条（保留以对照）
& $py scripts/R20/vacuous_curve.py
# 期望：traced_ratio 随 pool 从 0.14 升到 1.00（不是下降）
& $py scripts/R20/discriminative_power.py
# 期望：D_A 从 0.065 升到 0.750（单调上升）
```
