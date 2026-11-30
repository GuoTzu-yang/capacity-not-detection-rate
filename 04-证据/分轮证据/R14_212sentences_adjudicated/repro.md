# R14 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING="utf-8"
cd model1-arch

# 1) 语料：34 篇（R13 的 30 + 新增 4）
& $py -c "import os;print(len([f for f in os.listdir('out/external_corpus') if f.endswith('.src')]))"
# 期望 34

# 2) 提取 + 抽样 + 条件 3
& $py scripts/R14/extract_v5.py
# 期望：池 1163、不足 7 句 7 篇（未触发）、抽样 212

# 3) 任务书
& $py scripts/R14/task_v5.py
# 期望：coder_task_v5.md，约 37 KB

# 4) 两位编码者（各起 fresh agent，读同一份任务书，写各自 jsonl）
#    见本目录 data/ 的成品

# 5) κ
& $py scripts/R14/kappa212.py
# 期望：一致 185/212=87.3%、kappa 0.771
#       coderA 9/155=5.8% CI[3.1,10.7]
#       coderB 21/154=13.6% CI[9.1,19.9]
#       分歧：A-only 3、B-only 15

# 6) 第三人裁定
& $py scripts/R14/adjudicate.py
# 期望：15 条里维持 L3 8 条、改判 L1 7 条（全是量词界限）
#       base rate 17/155=11.0% CI[7.0,16.9]
#       两条线都未触发
```
