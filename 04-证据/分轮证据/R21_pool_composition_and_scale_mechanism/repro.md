# R21 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING = "utf-8"
cd model1-arch

# 1) 池组成对 EDC 的影响
& $py scripts/R21/pool_composition.py
# 期望：full 14.7% / no-int 28.4% / only-1e2 5.2% / only-1e3 4.7%
#       分层：no-int 时 1dp 70.5%、2dp 69.6%

# 2) 跨尺度机制核实
& $py scripts/R21/scale_effect.py
# 期望：1dp {None:17, 1.0:11, 0.01:16}
#       2dp {0.01:13, None:8, 1.0:2}
#       含换算 full 14.7% no-int 28.4%
#       关掉   full 26.7% no-int 20.3%
```
