# R23 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING = "utf-8"
cd model1-arch

# 前提：out/external_corpus_extracted/ 下已解压 34 篇 arXiv 源码
& $py scripts/R23/p3_tabular_pool.py
# 期望：可用 33 篇
#   EDC(scale)  中位 37.6%  [0.0%, 65.9%]
#   EDC(strict) 中位 37.8%  [0.4%, 70.5%]
#   strict>scale：24/33
```
