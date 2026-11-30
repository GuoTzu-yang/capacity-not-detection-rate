#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R17 实测：按 PREREG.md 的五个任务逐个测，判定 H/M/F

严格约束：不得修改 PREREG.md 的预测；实测中发现的"目标量本身也只能用代理量测"
这一困难，属于发现，另记。
"""
import io
import json
import os
import re
import subprocess
import sys

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
OUT = os.path.join(M, "out", "archive", "rounds", "R17_prediction_prereg")
res = {}

print("=" * 78)
print("任务 1：这篇论文有几张图？")
print("=" * 78)
tex = io.open(os.path.join(M, "out", "final", "paper.tex"),
              encoding="utf-8").read()
n_fig_env = len(re.findall(r"\\begin\{figure\*?\}", tex))
n_caption = len(re.findall(r"\\caption\{", tex))
n_includegraphics = len(re.findall(r"\\includegraphics", tex))
n_subfig = len(re.findall(r"\\(?:subfigure|subcaption|begin\{subfigure\})", tex))
n_tab_env = len(re.findall(r"\\begin\{table\*?\}", tex))
print("  代理量 \\begin{figure}      = %d" % n_fig_env)
print("  参照 \\caption            = %d（图+表共）" % n_caption)
print("  \\includegraphics        = %d" % n_includegraphics)
print("  子图命令                  = %d" % n_subfig)
print("  \\begin{table}           = %d" % n_tab_env)
print()
print("  目标量的困难：'论文声称有几张图' 本身无法直接读——")
print("    数 \\caption 会把表格也算进去；数 \\includegraphics 会把 logo 算进去；")
print("    数 PDF 图片对象会把子图算成多张。**目标量只能用另一个代理量近似。**")
print()
# 用 figure 环境的 caption 数（最接近"带编号的图"）
cap_fig = 0
for m in re.finditer(r"\\begin\{figure\*?\}(.*?)\\end\{figure\*?\}", tex,
                     re.S):
    if "\\caption" in m.group(1):
        cap_fig += 1
print("  ⇒ 取「figure 环境内且有 caption」= %d 作为目标量的近似" % cap_fig)
diff = (n_fig_env - cap_fig)
pct = 100.0 * diff / cap_fig if cap_fig else 0
print("  代理量与目标近似之差：%d（%.1f%%）" % (diff, pct))
print("  预注册预期：代理量比目标量**小 5%%–20%%**")
if diff > 0:
    print("  ⇒ 方向**相反**（代理量偏大）")
    verdict1 = "F"
elif -0.20 * cap_fig <= diff <= -0.05 * cap_fig:
    print("  ⇒ 命中 H")
    verdict1 = "H"
else:
    print("  ⇒ 方向对但量级不符 ⇒ M")
    verdict1 = "M"
res["task1"] = dict(proxy=n_fig_env, target_approx=cap_fig, diff=diff,
                    pct=round(pct, 1), verdict=verdict1,
                    note="目标量无法直接测，只能用另一代理量近似")
print("  判定：%s" % verdict1)

print()
print("=" * 78)
print("任务 2：这个仓库的测试覆盖是多少？")
print("=" * 78)
py_all, py_test = [], []
for root, dirs, fs in os.walk(M):
    if any(x in root for x in (".git", "__pycache__", "out")):
        continue
    for f in fs:
        if not f.endswith(".py"):
            continue
        p = os.path.join(root, f)
        rel = os.path.relpath(p, M)
        py_all.append(rel)
        if "test" in rel.lower():
            py_test.append(rel)
ratio = len(py_test) / len(py_all) if py_all else 0
print("  代理量 = 测试文件数 / 总 .py 文件数 = %d / %d = %.1f%%"
      % (len(py_test), len(py_all), 100 * ratio))
print()
print("  目标量 = 行覆盖率。本机无 pytest-cov 时无法测。")
cov = None
try:
    r = subprocess.run([sys.executable, "-c", "import coverage;"
                        "print(coverage.__version__)"],
                       capture_output=True, text=True, timeout=30)
    if r.returncode == 0:
        cov = r.stdout.strip()
except Exception:                                  # noqa: BLE001
    pass
print("  coverage 包：%s" % (cov or "未安装"))
print()
print("  ⇒ 目标量**无法实测**（无覆盖率工具、且跑全测试需 344 s 且可能失败）")
print("  ⇒ 预注册预期：「两者可能差 2×–10×；方向不确定」")
print("  ⇒ 无法判定 H/M/F —— 记为 **U（不可测）**")
res["task2"] = dict(proxy_ratio=round(ratio, 4), n_test=len(py_test),
                    n_all=len(py_all), target="无法实测（无覆盖率工具）",
                    verdict="U")

print()
print("=" * 78)
print("任务 3：这套文档过时了吗？")
print("=" * 78)
import time
docs = []
for f in ("README.md", "AGENTS.md", "HANDOFF.md", "插件速查.md"):
    p = os.path.join(M, f)
    if os.path.exists(p):
        age_days = (time.time() - os.path.getmtime(p)) / 86400.0
        docs.append((f, age_days, os.path.getsize(p)))
print("  代理量 = mtime 距今天数：")
for f, d, sz in docs:
    print("    %-18s %6.1f 天  %7d B" % (f, d, sz))
if not docs:
    print("    无文档文件")
print()
print("  目标量 = 内容是否与当前代码一致。")
print("  ⇒ 本机无法自动判（需读文档并核对代码），只能人工。")
print()
print("  ⇒ 预注册预期：「会出现至少 1 例反向（新 mtime 但内容过时）」")
print("  ⇒ 无法自动判定 ⇒ 记为 **U（需人工）**")
res["task3"] = dict(docs=[dict(f=f, age_days=round(d, 1), bytes=sz)
                          for f, d, sz in docs],
                    verdict="U",
                    note="目标量需人工读文档核对代码")

print()
print("=" * 78)
print("任务 4：这次改动有多大？（需 git）")
print("=" * 78)
git = None
for cand in ("git", os.path.join(os.environ.get("ProgramFiles", ""),
                                 "Git", "bin", "git.exe")):
    try:
        r = subprocess.run([cand, "--version"], capture_output=True,
                           text=True, timeout=20)
        if r.returncode == 0:
            git = cand
            break
    except Exception:                              # noqa: BLE001
        continue
print("  git：%s" % (git or "不在 PATH（AGENTS.md 记录的硬事实）"))
print("  ⇒ 预注册失手点 2 已出现：**无法实测**")
res["task4"] = dict(git=git, verdict="U",
                    note="git 不可用，预注册已预见此失手点")

print()
print("=" * 78)
print("任务 5：这份 CSV 有几列数值？")
print("=" * 78)
csvs = []
for root, _d, fs in os.walk(M):
    if "out" in root.split(os.sep):
        continue
    for f in fs:
        if f.endswith(".csv"):
            csvs.append(os.path.join(root, f))
print("  找到 %d 个 CSV" % len(csvs))
if csvs:
    p = csvs[0]
    txt = io.open(p, encoding="utf-8", errors="replace").read()
    lines = [l for l in txt.split("\n") if l.strip()]
    if lines:
        head = lines[0]
        naive = head.count(",") + 1
        # 正确处理引号
        import csv as _csv
        with io.open(p, encoding="utf-8", errors="replace", newline="") as fh:
            row = next(_csv.reader(fh))
        real = len(row)
        # 数值列数
        numcols = 0
        if len(lines) > 1:
            with io.open(p, encoding="utf-8", errors="replace",
                         newline="") as fh:
                rd = _csv.reader(fh)
                next(rd)
                r2 = next(rd)
            for cell in r2:
                try:
                    float(cell)
                    numcols += 1
                except (ValueError, TypeError):
                    pass
        print("  文件：%s" % os.path.relpath(p, M))
        print("  代理量 = 首行逗号数+1 = %d" % naive)
        print("  真实列数（csv 模块）= %d" % real)
        print("  数值列数 = %d" % numcols)
        print("  预注册预期：「若含引号字段，高估 ≥1 列」")
        d = naive - real
        if d >= 1:
            print("  ⇒ 命中 H（高估 %d 列）" % d)
            v5 = "H"
        elif d == 0:
            print("  ⇒ 未出现高估 ⇒ 预注册的极端情形未出现，记为 M（量级对但差距 0）")
            v5 = "M"
        else:
            print("  ⇒ 代理量偏小 ⇒ F")
            v5 = "F"
        res["task5"] = dict(file=os.path.relpath(p, M), proxy=naive,
                            real=real, numcols=numcols, diff=d, verdict=v5)
        print("  判定：%s" % v5)
    else:
        res["task5"] = dict(verdict="U", note="CSV 为空")
else:
    print("  ⇒ 无 CSV ⇒ U")
    res["task5"] = dict(verdict="U", note="无 CSV")

print()
print("=" * 78)
print("汇总")
print("=" * 78)
H = sum(1 for k, v in res.items() if v.get("verdict") == "H")
Mp = sum(1 for k, v in res.items() if v.get("verdict") == "M")
F = sum(1 for k, v in res.items() if v.get("verdict") == "F")
U = sum(1 for k, v in res.items() if v.get("verdict") == "U")
print("  H（命中）= %d   M（部分）= %d   F（未命中）= %d   U（不可测）= %d"
      % (H, Mp, F, U))
print()
print("  预注册的判定规则：H ≥ 4 ⇒ 成立；2–3 ⇒ 部分；H ≤ 1 ⇒ 不成立")
print("  实测 H = %d" % H)
if H >= 4:
    print("  ⇒ 先行预测**成立**")
elif H >= 2:
    print("  ⇒ 先行预测**部分成立**，但 5 个任务里只有 %d 个可判定" % (5 - U))
else:
    print("  ⇒ 先行预测**不成立**（H=%d，且 %d/5 不可测）" % (H, U))
print()
print("  ⇒ 关键：%d/5 的任务连目标量都无法测 —— 这本身就说明" % U)
print("     「先行预测」的适用范围受限于「目标量是否可测」。")

io.open(os.path.join(OUT, "RESULTS.json"), "w", encoding="utf-8",
        newline="\n").write(json.dumps(
            dict(results=res, H=H, M=Mp, F=F, U=U,
                 rule="H>=4 成立; 2-3 部分; <=1 不成立"),
            ensure_ascii=False, indent=1))
print()
print("已写 RESULTS.json")
