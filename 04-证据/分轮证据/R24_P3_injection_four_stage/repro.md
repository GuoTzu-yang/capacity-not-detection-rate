# R24 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING = "utf-8"
cd model1-arch

# 1) 单篇验证（20 条，含四段）
& $py scripts/R24/p3_inject_v2.py
# 期望：2004.14974，E_cov 2 / E_disc 4 / E_det 4 / E_abs 10

# 2) 8 篇 170 条
& $py scripts/R24/p3_inject_v3.py
# 期望：E_abs 79 (46.5%)，逃逸 84.1%，误报 10.017%

# 3) 条件性分解
& $py scripts/R24/p3_abs_conditional.py
# 期望：基线 PASS 6 篇 130 条，E_abs 60.8%，detected 0，逃逸 100%
#       基线 FAIL 2 篇 40 条，detected 67.5%，逃逸 32.5%
#       P(PASS)=0.750 × P(E_abs|PASS)=0.608 = 0.456 ≈ 实测 0.465

# 4) 核实 untraced 的键名（第 35 次错误的证据）
& $py scripts/R24/check_untraced.py
# 期望：untraced 是 [{'token': '1.096', 'line': ...}]
```
