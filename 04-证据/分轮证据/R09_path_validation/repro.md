# R09 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING="utf-8"
cd model1-arch

# 1) 看 path 的产生方式（第一段就是文件名）
& $py -c "import io,re
t=io.open('tools/freeze_paper_numbers.py',encoding='utf-8').read()
i=t.find('got = walk')
print(t[i-200:i+300])"

# 2) 前缀分布
& $py -c "import json
from collections import Counter
fz=json.load(open('out/final/冻结数字.json',encoding='utf-8'))
c=Counter(str(it['path']).split('.')[0] for it in fz['items'])
print(c.most_common(12))"

# 3) 解析率
& $py -c "import json
d=json.load(open('out/path_resolution_final.json'))
print('可解析',d['resolvable'],'/',d['total'])
print('虚拟',d['virtual'])
print('失败',d['failed'],d['fail_kinds'])
print('值不一致',d['mismatch'])"
# 期望 758/864  73  33 {bad-seg:11, no-file:22}  0

# 4) 核 problems[0] 真的有 pdf_bytes（证明数据本身可信）
& $py -c "import json
o=json.load(open('out/final/data.json',encoding='utf-8'))
print(sorted(o['problems'][0].keys()))"
```
