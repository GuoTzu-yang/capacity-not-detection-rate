# R02 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING="utf-8"
cd model1-arch

# 1) 取 23 个 D_computed token 及其上下文
& $py -c "import sys;sys.path.insert(0,'.');import untraced as U,verify as V,json,io,os
cfg=json.load(io.open('runs.json',encoding='utf-8'));rows=[]
for n,it in cfg.items():
    d=it['out']; t=io.open(os.path.join(d,'paper.tex'),encoding='utf-8').read()
    dv=U.data_values_of(U.find_data_file(d))
    for u in (V.trace(t,V.load_outputs(d)).get('untraced') or []):
        if U.classify_token(u['token'],dv)=='D_computed':
            rows.append((n,u['token']))
print(len(rows),'个 D_computed')"
# 期望 23

# 2) 算术核对（红队指控的那两个数）
& $py -c "print('143/5690=%.2f%%'%(143/5690*100));print('23/143=%.2f%%'%(23/143*100))"
# 期望 2.51% / 16.08%

# 3) 111 个百分比的重算结果（归档副本）
& $py -c "import json;d=json.load(open('out/phase1_pct_audit.json'));print('checked',d['checked'],'wrong',d['n_wrong'])"
# 期望 checked 94 wrong 0（另 17 个在正文，单独重算）
```