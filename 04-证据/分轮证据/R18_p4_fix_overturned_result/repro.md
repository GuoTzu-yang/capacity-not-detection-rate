# R18 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING = "utf-8"
cd model1-arch

# 1) 生成 P4 修正版任务书
& $py scripts/R18/task_p4fix.py
# 期望：coder_task_v5_p4fixed.md，约 38 KB
#       含 12 个量词界限词 + 7 行对照表

# 2) 两位编码者重判 212 句（各起 fresh agent，读同一份新任务书）
#    见 data/coderA_212_p4fixed.jsonl / coderB_212_p4fixed.jsonl

# 3) 算新 κ
& $py scripts/R18/kappa_p4fix.py
# 期望：4 分类 κ 0.768；二分类 κ 0.623；PABAK 0.840
#       正类一致率 17/34 = 50.0%
#       base rate A 31/152=20.4% B 20/156=12.8% 均值 16.6% CI[11.6,23.3]
#       ⇒ 成事线触发
```
