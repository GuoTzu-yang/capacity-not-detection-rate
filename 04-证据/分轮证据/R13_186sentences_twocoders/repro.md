# R13 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING="utf-8"
cd model1-arch

# 1) 取语料（可复现：URL 写死）
& $py scripts/R13/fetch25.py
# 期望：新下载 25、失败 0、语料目录 30 个 .src、共约 111 MB

# 2) 提取 + 抽样 + 检验可推翻条件 3
& $py scripts/R13/extract_v4.py
# 期望：30 篇、合格句 984、不足 7 句的 6 篇、抽样 186 句
#       ⇒ 可推翻条件 3 未触发（6 < 10）

# 3) 任务书（186 句 + P1–P4，无标签）
& $py scripts/R13/task_186.py
# 期望：out/coder_task_186.md，约 33 KB

# 4) 两位独立编码者（需各起一个 fresh agent，读同一份任务书，写各自 jsonl）
#    提示词要点：先 NOISE → 逐条核对 P1-P4 → L2 → L1；必须正好 186 行

# 5) κ + base rate + Wilson CI + 对照两条线
& $py scripts/R13/kappa186.py
# 期望：一致 155/186、kappa 0.745
#       coderA 17/126=13.5% CI[8.6,20.5]
#       coderB 18/129=14.0% CI[9.0,21.0]
#       line_reached = "neither"
```

## 核可复现性：语料查询

```powershell
& $py -c "import json;d=json.load(open('out/corpus_query_log.json'))
print(d['query']); print(d['n_ids']); print(d['ids'][:5])"
# 期望 query 含 cat:cs.CL&max_results=25&sortBy=submittedDate
```
