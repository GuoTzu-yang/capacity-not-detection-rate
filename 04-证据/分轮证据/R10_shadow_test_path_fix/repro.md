# R10 复现

```powershell
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING="utf-8"
cd model1-arch

# 三场景影子测试（不改生产代码，monkey-patch 在内存里）
& $py scripts/R10/shadow.py
# 期望：
#   A 现有冻结表：原版 False 加强版 False ⇒ 一致
#   B 攻击表    ：原版 False 加强版 True  ⇒ 修法有效
#   C 正对照    ：都 False              ⇒ 不误伤

# 核场景 B 的攻击表确实复刻了 _rt_E2_bypass.txt 的 S4
& $py -c "import io;print(io.open('out/_rt_E2_bypass.txt',encoding='utf-8').read())"
# 期望看到 S4 path 全为 x1..x4 → gate=PASS verify=4/6 (66.7%)
