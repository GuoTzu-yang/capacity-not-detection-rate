# R17 复现

```powershell
$py = "<python 路径>"
$env:PYTHONIOENCODING = "utf-8"
cd model1-arch

# 先读预注册（不可改）
#   rounds/R17_prediction_prereg/PREREG.md

# 再跑实测
& $py scripts/R17/prereg_test.py
# 期望：H=0 M=2 F=0 U=3
#       任务1 代理 24 / 目标近似 24（差 0）
#       任务2 175/2433 = 7.2%（目标量不可测）
#       任务3 mtime 0.8/4.8/3.7/17.3 天（目标量需人工）
#       任务4 git 不可用
#       任务5 代理 1 / 真实 1（差 0）
```

## 核预注册没被改动

预注册文件的 mtime 应早于 RESULTS.json：

```powershell
& $py -c "import os,time
for f in ('PREREG.md','RESULTS.json'):
    p=os.path.join('out','archive','rounds','R17_prediction_prereg',f)
    print(f, time.strftime('%H:%M:%S', time.localtime(os.path.getmtime(p))))"
```
