# R01 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING="utf-8"
cd model1-arch

# 1) 核实红队说法一：L1263 的算术
& $py -c "print(143/5690*100, 263/5822*100, 28/143*100, 23/143*100)"
# 期望 2.51 4.52 19.58 16.08

# 2) 核实红队说法二：「72 份」是否是编的
& $py -c "import os,io,re; hits=0
for r,d,fs in os.walk('.'):
    for f in fs:
        if f.endswith(('.md','.json','.tex','.py')):
            try: t=io.open(os.path.join(r,f),encoding='utf-8',errors='replace').read()
            except: continue
            hits+=len(re.findall(r'72\s*(?:份|个)?\s*(?:沙箱|sandbox|报告)',t))
print('72 份沙箱 命中',hits)"
# 期望 1（只有 directions.md）

# 3) 语料规模
& $py -c "import json;print(len(json.load(open('runs.json'))))"
# 期望 23
```