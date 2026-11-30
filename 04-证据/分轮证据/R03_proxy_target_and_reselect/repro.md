# R03 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING="utf-8"
cd model1-arch

# 1) 语料里 tokens 出现几次
& $py -c "import io,os,re,json
cfg=json.load(io.open('runs.json',encoding='utf-8'));n=0
for _,it in cfg.items():
    p=os.path.join(it['out'],'paper.tex')
    if os.path.exists(p): n+=len(re.findall(r'\btokens?\b', io.open(p,encoding='utf-8').read()))
print('tokens 出现',n,'次')"
# 期望 0

# 2) 「数字+可数名词」总量
& $py -c "import json;d=json.load(open('out/unitless-counts.json'));print(d['total'],d['by_noun'])"
# 期望 299 与 {observations:110, designs:97, predictors:44, samples:22, factor:22, variable:4}
```