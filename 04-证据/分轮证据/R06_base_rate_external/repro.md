# R06 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING="utf-8"
cd model1-arch

# 1) 取语料（5 篇 arXiv 源码，gzip）
& $py -c "import urllib.request,io,os
os.makedirs('out/external_corpus',exist_ok=True)
for aid in ('2406.19276','2305.14251','2112.12870','2210.13777','2004.14974'):
    req=urllib.request.Request('https://arxiv.org/e-print/'+aid,headers={'User-Agent':'Mozilla/5.0'})
    d=urllib.request.urlopen(req,timeout=60).read()
    io.open('out/external_corpus/'+aid+'.src','wb').write(d)
    print(aid,len(d))"
# 期望 5 行，合计约 20.9 MB

# 2) 解压（tar.gz，每篇含多个 .tex）
#    见 scripts/R06/extract_arxiv.py

# 3) 提取 + 过滤 + 抽样（三重过滤 F1/F2/F3，seed=20261129）
#    见 scripts/R06/sample_ext2.py
#    期望：28 句，每篇 6 句

# 4) 标注并算 base rate + Wilson CI
#    见 scripts/R06/base_rate.py
#    期望：L1=13 L2=2 L3=4 NOISE=9；4/19=21.1%；CI [8.5%,43.3%]
```

## 手动核对 base rate

```powershell
& $py -c "import json
d=json.load(open('out/base_rate_result.json'))
print('valid',d['valid'],'L3',d['n_l3'],'rate',d['base_rate'],'CI',d['ci95'])
for r in d['rows']:
    if r['label']=='L3': print(r['i'],r['topic'],r['why'][:50])"
```
