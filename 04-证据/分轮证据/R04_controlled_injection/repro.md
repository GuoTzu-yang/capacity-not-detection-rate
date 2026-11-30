# R04 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING="utf-8"
cd model1-arch

# 0) 前置：装对照工具
& $py -m pip install --no-cache-dir report-workflow

# 1) 最小 source（6 行）
& $py -c "import io;io.open('out/controlled/source_min.txt','w',encoding='utf-8',newline='\n').write(chr(10).join(['# Frozen values','derived.untraced_tokens = 5690','derived.untraced_count = 143','derived.untraced_pct = 2.51','derived.computed_values = 23','derived.computed_pct = 16.1']))"

# 2) 单句 + 最小 source，看 rc
& $py -m report_workflow check-draft out/controlled/d_C0_base.txt --source out/controlled/source_min.txt
echo "rc=$LASTEXITCODE"   # 期望 0

& $py -m report_workflow check-draft out/controlled/d_M2_unit.txt --source out/controlled/source_min.txt
echo "rc=$LASTEXITCODE"   # 期望 0（漏检）

& $py -m report_workflow check-draft out/controlled/d_M1_arithmetic.txt --source out/controlled/source_min.txt
echo "rc=$LASTEXITCODE"   # 期望 2（检出）

# 3) 归档结果
& $py -c "import json;print(json.load(open('out/controlled2-test.json'))[:2])"
```