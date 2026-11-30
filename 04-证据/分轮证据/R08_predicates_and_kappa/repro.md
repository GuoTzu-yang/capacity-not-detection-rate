# R08 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING="utf-8"
cd model1-arch

# 1) 语料已在 R06 取过：out/external_corpus/*.src（5 篇 gzip）
& $py -c "import os;print(sorted(os.listdir('out/external_corpus')))"

# 2) 解压（若未解压）
#    scripts/R06/extract_arxiv.py

# 3) 提取器 v3：保住句法 + 表格残留可识别
#    scripts/R08/extract_v3.py
#    期望：VeriScore 6 / FActScore 15 / AIS 3 / SciFact-Open 12 / FactOrFiction 20-21

# 4) 抽样 27 句（seed=20261129，与 R06 同 seed 以便对照）
& $py -c "import json;d=json.load(open('out/base_rate_sample_v3.json'));print(len(d),'句')"
# 期望 27

# 5) kappa（含第 12 句修正）
& $py -c "import json
d=json.load(open('out/kappa_v3_final.json'))
print('一致性',d['agree'],'/',d['n'],'=',round(100*d['po'],1),'%')
print('kappa',d['kappa'])
print('verdict',d['verdict'])
print('mine',d['base_rate']['mine'])
print('coder2',d['base_rate']['coder2'])"
# 期望 22/27=81.5%  kappa=0.65  实质性一致
#      mine 5/25=0.20 CI[0.089,0.391]
#      coder2 6/23=0.2611 CI[0.125,0.465]

# 6) 核第 12 句是否真有 58%
& $py -c "import json
d=json.load(open('out/base_rate_v3_result.json'))
s=[r for r in d['rows'] if r['i']==12][0]['sentence']
print(len(s),'字'); print(s[-90:])
print('含58:','58' in s)"
```
