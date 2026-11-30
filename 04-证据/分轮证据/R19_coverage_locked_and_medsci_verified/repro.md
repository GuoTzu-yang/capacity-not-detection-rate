# R19 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING = "utf-8"
cd model1-arch

# 1) 核覆盖率归属（三个口径 + 差集）
& $py scripts/R19/attr_coverage.py
# 期望：extract_numbers 232；正则全文 598；正则 body 592
#       差集：单字符 142 / 列宽 20 / 年份区间 2 / 千分位 1

# 2) 核 PLAUSIBLE_META 与 729 的来源
& $py scripts/R19/attr3.py
# 期望：PLAUSIBLE_META = {1..10,12,16,24,30,31,365}
#       扫全部 .tex：paper.tex 598、runs/prediction 387、kzs2026 752
#       729 无任何文件命中

# 3) 核 MedSci 存在（联网）
#    https://arxiv.org/abs/2606.09500
#    https://arxiv.org/html/2606.09500v4  → 正文 27/27 vs 11/27、74/136 exact
#    https://github.com/Aperivue/medsci-skills  → MIT，v3.8.0
```
