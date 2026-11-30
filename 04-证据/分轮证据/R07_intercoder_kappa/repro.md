# R07 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING="utf-8"
cd model1-arch

# 1) 从 R06 结果剥离标签，只留 19 句（泄漏检查应为 0）
& $py -c "import json
d=json.load(open('out/base_rate_result.json'))
valid=[r for r in d['rows'] if r['label']!='NOISE']
print(len(valid),'句')
leak=[r for r in valid if 'label' in r or 'why' in r]
print('泄漏',len(leak))"

# 2) 任务书（中性判据 + 19 句）
& $py -c "import io;print(io.open('out/coder2_task.md',encoding='utf-8').read()[:600])"

# 3) κ 与两种 base rate
& $py -c "import json
d=json.load(open('out/coder2_kappa.json'))
print('n',d['n'],'po',d['po'],'pe',d['pe'],'kappa',d['kappa'])
print('mine',d['mine_rate'],'coder2',d['coder2_rate'])
print(d['verdict'])"
# 期望 n=19 po=0.4737 pe=0.321 kappa=0.2238
#      mine=0.2105 coder2=0.4737
#      verdict=轻微一致（κ 0.2-0.4）⇒ base rate 不可信

# 4) 逐句分歧（自己核一遍方向是否系统性）
& $py -c "import json
d=json.load(open('out/coder2_kappa.json'))
for p in d['pairs']:
    if not p['agree']: print(p['coder2_i'],p['orig_i'],p['mine'],'vs',p['coder2'],'|',p['c2_why'][:40])"
```
