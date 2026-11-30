# R05 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING="utf-8"
cd model1-arch

# 1) 核实红队引用的文件是否真实存在
& $py -c "import os
for f in ('out/naive_baseline.json','out/_rt_E2_bypass.txt','out/_rt_E2_un23.txt','out/_rt_E2_tolfix.txt','out/_rt_E2_sum23.txt','out/rt7_ops_corpus_before.json'):
    print(('存在' if os.path.exists(f) else '不存在'), f, (os.path.getsize(f) if os.path.exists(f) else 0))"

# 2) 读绕过证据
& $py -c "import io;print(io.open('out/_rt_E2_bypass.txt',encoding='utf-8').read())"

# 3) 864 条 path 的分布
& $py -c "import json,os
fz=json.load(open('out/final/冻结数字.json',encoding='utf-8'))
items=fz['items'];paths=[str((it or {}).get('path') or '') for it in items]
D='out/final';real=0
for p in paths:
    if p.strip() and p.strip().lower() not in ('self','paper','tex'):
        c=p if os.path.isabs(p) else os.path.join(D,p)
        if os.path.exists(c): real+=1
print('条目',len(items),'空',sum(1 for p in paths if not p.strip()),
      'selfish',sum(1 for p in paths if p.strip().lower() in ('self','paper','tex')),
      '指向真实文件',real)"
# 期望 864 0 0 0

# 4) 自证判定的实际实现（函数名不是 _self_proving）
& $py -c "import io,re;t=io.open('verify.py',encoding='utf-8').read()
i=t.find('def _looks_self_proved');print(t[i:i+700])"
```