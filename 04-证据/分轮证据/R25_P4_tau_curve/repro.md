# R25 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING = "utf-8"
cd model1-arch

& $py scripts/R25/p4_tau.py
# 期望：
#   tol 0.020 τ 0.980 → E_abs 38  det 68  逃逸 60.0%
#   tol 0.050 τ 0.950 → E_abs 59  det 47  逃逸 72.4%
#   tol 0.100 τ 0.900 → E_abs 79  det 27  逃逸 84.1%   ← 与 R24 一致
#   tol 0.200 τ 0.800 → E_abs 88  det 18  逃逸 89.4%
#   tol 0.500 τ 0.500 → E_abs 106 det 0   逃逸 100.0%
#   τ 0.999          → E_abs 0   det 106 逃逸 37.6%（结构性基线）
#   E_cov/E_disc/E_det 恒为 15/21/28
```
