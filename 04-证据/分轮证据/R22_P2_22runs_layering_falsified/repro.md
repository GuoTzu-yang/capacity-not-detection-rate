# R22 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING = "utf-8"
cd model1-arch

& $py scripts/R22/p2_runs.py
# 期望：22 篇
#   EDC(scale) 中位 19.0% [4.0%, 56.5%]
#   EDC(strict) 中位 22.0% [9.9%, 57.4%]
#   strict>scale：20/22
#   形态单调：0/22  ← 关键否定结果
```
