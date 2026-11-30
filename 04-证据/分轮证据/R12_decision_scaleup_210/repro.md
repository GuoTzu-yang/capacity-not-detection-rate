# R12 复现

## 核红队最致命的一条（`paper.py` 模板）

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING="utf-8"
cd model1-arch

& $py scripts/R12/check_paperpy.py
# 期望：45 行含数量名词，其中 43 行在 f-string 字面量内、2 行在变量内
#       L397 / L603 两行原文可见
```

## 核「三项非零发现」

```powershell
& $py -c "import json
d=json.load(open('out/phase1_pct_audit.json'))
print('算术层：', d['checked'], '个百分比，', d['n_wrong'], '个算错')"
# 期望 94 0

& $py -c "import json
d=json.load(open('out/kappa_v3_final.json'))
print('L3 需求率：mine', d['base_rate']['mine'])
print('           coder2', d['base_rate']['coder2'])
print('kappa', d['kappa'])"
# 期望 mine 5/25=0.20 CI[0.089,0.391]
#      coder2 6/23=0.2611 CI[0.125,0.465]
#      kappa 0.65
```

## 两个量不可互换（这是 v1 的核心错误）

| 量 | 命令 | 期望 |
|---|---|---|
| 算术层错率 | 上一段第 1 条 | 0/94 |
| L3 需求率 | 上一段第 2 条 | 20–26% |

**⇒ 0 与 20% 是两个不同的量，分母/语料/仪器全不同。**
