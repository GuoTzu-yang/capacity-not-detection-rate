#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""robustness_r9.py — 补测五项「[未]」（遗留 1）与 R4 的 17 字符余量（遗留 2）。

原来标的五项：
    a. LongPathsEnabled（Windows 260 限制能不能解除）
    b. 跨文件系统 os.walk 顺序  ← 需要格式化 U 盘，本机做不到
    c. 磁盘写满                ← 改成「只读目标」近似
    d. 并发写**不同**文件      ← 能测
    e. 断电                    ← 改成 kill -9（SIGKILL，不给清理机会）

外加 R4 的余量：
    f. 把路径拉长到 260 以上，看脚本会不会失败

判定口径：能测的给实测，测不了的明说测不了（不写「没有」）。
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import json
import os
import subprocess
import sys
import tempfile
import time

PY = sys.executable
ARCH = _root()
EV = _dir_of('evidence')
BIN = _dir_of('scripts')
J = os.path.join(BIN, "external_corpus_judge.py")


def sec(title):
    print()
    print("=" * 72)
    print(title)
    print("=" * 72)


def main():
    print("R9 补测：五项 [未] + R4 余量")

    # ── a. LongPathsEnabled
    sec("a · LongPathsEnabled（Windows 260 上限能不能解除）")
    try:
        out = subprocess.run(
            ["reg", "query",
             r"HKLM\SYSTEM\CurrentControlSet\Control\FileSystem",
             "/v", "LongPathsEnabled"],
            capture_output=True, text=True, timeout=30)
        txt = (out.stdout or "") + (out.stderr or "")
        print("  注册表输出: %s" % " | ".join(l.strip() for l in txt.split("\n") if l.strip())[:160])
        enabled = "0x1" in txt
        print("  判定: %s" % ("已启用（>260 路径可用）" if enabled else "**未启用** —— 260 仍然是硬限制"))
    except Exception as e:
        print("  查不到: %s" % e)

    # ── f. 超长路径实测
    sec("f · 把路径拉长到 260 以上，脚本会不会失败")
    base = tempfile.mkdtemp(prefix="r9long_")
    # 造一条超过 260 的路径
    deep = base
    try:
        while len(deep) < 270:
            deep = os.path.join(deep, "d" * 40)
            os.makedirs(deep, exist_ok=True)
        print("  造出的路径长 %d" % len(deep))
        probe = os.path.join(deep, "probe.txt")
        io.open(probe, "w", encoding="utf-8").write("ok")
        print("  写入: 成功")
        print("  判定: **能建>260 的路径** —— 说明这台机器的进程路径上限已解除")
        os.remove(probe)
    except Exception as e:
        print("  在第 %d 字符处失败: %s: %s" % (len(deep), type(e).__name__, str(e)[:70]))
        print("  判定: **260 仍是硬限制** —— 长路径会在这里断")
    finally:
        import shutil
        shutil.rmtree(base, ignore_errors=True)

    # ── c. 只读目标（近似「磁盘满/无权限」）
    sec("c · 目标文件只读（近似磁盘满 / 无写权限）")
    victim = os.path.join(EV, "external_corpus_judge.json")
    orig = io.open(victim, encoding="utf-8").read()
    try:
        os.chmod(victim, 0o444)
        r = subprocess.run([PY, J], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=600)
        tail = "\n".join((r.stdout or "").strip().split("\n")[-2:])
        print("  退出码 %d" % r.returncode)
        print("  %s" % tail.replace("\n", " | ")[:150])
        print("  判定: %s" % ("报错退出" if r.returncode != 0 else "静默继续（原子写那步跳过了？）"))
    finally:
        os.chmod(victim, 0o644)
        cur = io.open(victim, encoding="utf-8").read()
        if cur != orig:
            io.open(victim, "w", encoding="utf-8", newline="\n").write(orig)
            print("  （已恢复原产物）")

    # ── d. 并发写不同文件
    sec("d · 两个脚本同时跑，各写各的产物")
    A = os.path.join(BIN, "semantic_defect_probe.py")
    B = os.path.join(BIN, "gate_samples.py")
    ja = os.path.join(EV, "semantic_defect_probe.json")
    jb = os.path.join(EV, "gate_samples.json")
    ha = io.open(ja, encoding="utf-8").read()
    hb = io.open(jb, encoding="utf-8").read()
    pa = subprocess.Popen([PY, A], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pb = subprocess.Popen([PY, B], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ra, rb = pa.wait(timeout=300), pb.wait(timeout=300)
    ok_a = json.load(io.open(ja, encoding="utf-8")) is not None
    ok_b = json.load(io.open(jb, encoding="utf-8")) is not None
    same_a = io.open(ja, encoding="utf-8").read() == ha
    same_b = io.open(jb, encoding="utf-8").read() == hb
    print("  退出码 %d / %d" % (ra, rb))
    print("  两份产物都可解析: %s / %s" % (ok_a, ok_b))
    print("  与单跑逐字节相同: %s / %s" % (same_a, same_b))
    print("  判定: %s" % ("健壮" if (ok_a and ok_b and same_a and same_b) else "**有问题**"))

    # ── e. SIGKILL（近似断电）
    sec("e · SIGKILL（不给清理机会，近似断电）")
    victim2 = os.path.join(EV, "external_corpus_judge.json")
    orig2 = io.open(victim2, encoding="utf-8").read()
    t0 = time.time()
    p = subprocess.Popen([PY, J], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(4.0)
    p.kill()          # Windows 上等于 TerminateProcess，不给任何清理
    p.wait()
    print("  在 %.1fs 处强杀（脚本全程约 8.7s）" % (time.time() - t0))
    if not os.path.exists(victim2):
        print("  产物: 不存在（下游会报缺失）")
        verdict = "健壮（无产物）"
    else:
        txt = io.open(victim2, encoding="utf-8").read()
        try:
            json.loads(txt)
            same = (txt == orig2)
            print("  产物: 可解析 %d B%s" % (
                len(txt), "（等于旧版）" if same else "（新内容）"))
            verdict = "健壮（原子写保证不撕裂）"
        except Exception as e:
            print("  产物: **存在但不可解析** %s" % type(e).__name__)
            verdict = "**不健壮（留下半截文件）**"
    print("  判定: %s" % verdict)
    tmp = victim2 + ".tmp"
    if os.path.exists(tmp):
        print("  残留 .tmp: 是（%d B）" % os.path.getsize(tmp))
        os.remove(tmp)
    else:
        print("  残留 .tmp: 否")

    # ── b. 跨文件系统
    sec("b · 跨文件系统 os.walk 顺序")
    print("  **测不了**：需要格式化一个 exFAT/FAT32 卷再拷语料，本机没有可写外部卷。")
    print("  已测到的替代证据：同一 NTFS 卷上连跑 5 次，535 条路径顺序完全一致（r8 记录）。")
    print("  判定: [未] —— 不是「没有风险」，是「这一项没测」。")


if __name__ == "__main__":
    main()
