#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""robustness_r5.py — R5 并发与重入。

为什么这一维危险：
    所有脚本都是「跑完把 json 一次性写到固定路径」。如果两个进程同时写，
    可能出现三种结局：
      ① 后写的覆盖先写的    → 结果正确（因为确定性）
      ② 两个进程交错写      → **截断的 json**（最危险：文件存在、能被打开、
                              但只有一半内容。核会报错，但如果没人跑核，
                              下游读到的是一个半截产物）
      ③ 一个正在读、一个正在写 → 读到空文件

    R8 已经证明「没有随机性」，所以 ① 的情况结果应当一致。
    真正要测的是 ② 和 ③ 有没有发生。

测法：
    A. 并发跑同一脚本两份，检查产物 json 是否可解析、是否与单跑一致
    B. 循环 20 次并发，直到抓到一次坏状态（或确认 20 次都干净）
    C. 跑一半 kill 掉，看留下的是「无产物」还是「半截产物」

判定：
    产物始终可解析且与单跑一致 → 健壮
    偶发截断                    → 不健壮（说清概率）
    中断留下半截文件            → 不健壮（下游会消费它）
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import json
import os
import shutil
import subprocess
import sys
import time

PY = sys.executable
ARCH = _root()
EV = _dir_of('evidence')
BIN = _dir_of('scripts')


def load_ok(p):
    """能打开且能解析？返回 (ok, 长度或错误)。"""
    try:
        with io.open(p, encoding="utf-8") as fh:
            txt = fh.read()
        if not txt.strip():
            return False, "空文件"
        json.loads(txt)
        return True, len(txt)
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, str(e)[:60])


def main():
    print("=" * 72)
    print("R5 并发与重入")
    print("=" * 72)
    print()

    # 挑一个跑得快、写单个 json 的脚本
    script = os.path.join(BIN, "semantic_defect_probe.py")
    out = os.path.join(EV, "semantic_defect_probe.json")

    # 基线
    print("[基线] 单跑一次")
    cp = subprocess.run([PY, script], capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=300)
    ok, info = load_ok(out)
    baseline_ok = ok
    baseline_text = io.open(out, encoding="utf-8").read() if ok else ""
    print("    退出码 %d · 产物可解析: %s (%s)" % (cp.returncode, ok, info))
    print()

    results = []

    # ── A. 并发跑两份
    print("[A] 同时起两个进程跑同一个脚本")
    procs = [subprocess.Popen([PY, script], stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) for _ in range(2)]
    rcs = [p.wait(timeout=300) for p in procs]
    for p in procs:
        p.stdout.close()
        p.stderr.close()
    ok, info = load_ok(out)
    same = (io.open(out, encoding="utf-8").read() == baseline_text) if ok else False
    verdict = "健壮" if (ok and same) else ("**不健壮**" if not ok else "结果不一致")
    print("    两个进程退出码: %s" % rcs)
    print("    产物可解析: %s (%s) · 与单跑一致: %s" % (ok, info, same))
    print("    判定: %s" % verdict)
    results.append(("A 并发 1 轮", verdict))
    print()

    # ── B. 并发 20 轮，找截断
    print("[B] 并发 20 轮，每轮检查产物是否可解析")
    bad = 0
    bad_detail = []
    for i in range(20):
        procs = [subprocess.Popen([PY, script], stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL) for _ in range(2)]
        for p in procs:
            p.wait(timeout=300)
        ok, info = load_ok(out)
        if not ok:
            bad += 1
            bad_detail.append((i, info))
    verdict = "健壮（20/20 干净）" if bad == 0 else "**不健壮**（%d/20 坏）" % bad
    print("    坏状态: %d / 20" % bad)
    for i, d in bad_detail[:3]:
        print("      第 %d 轮: %s" % (i, d))
    print("    判定: %s" % verdict)
    results.append(("B 并发 20 轮", verdict))
    print()

    # ── C. 跑到一半 kill
    print("[C] 启动后 0.3 秒 kill，看留下什么")
    # 先把产物移走，才能分清「没写」和「写了半截」
    if os.path.exists(out):
        shutil.copy(out, out + ".r5bak")
        os.remove(out)
    p = subprocess.Popen([PY, script], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    time.sleep(0.3)
    p.kill()
    p.wait()
    if not os.path.exists(out):
        verdict = "健壮（无产物，下游会报缺失）"
        detail = "产物不存在"
    else:
        ok, info = load_ok(out)
        if ok:
            verdict = "有余量（写完了）"
            detail = "可解析，%s" % info
        else:
            verdict = "**不健壮（留下半截文件）**"
            detail = "存在但不可解析: %s" % info
    print("    kill 后产物: %s" % detail)
    print("    判定: %s" % verdict)
    results.append(("C 中途 kill", verdict))
    # 恢复
    if os.path.exists(out + ".r5bak"):
        shutil.move(out + ".r5bak", out)
    print()

    # ── 恢复后确认
    print("[恢复后] 重跑一次")
    subprocess.run([PY, script], capture_output=True, timeout=300)
    ok, info = load_ok(out)
    print("    产物可解析: %s (%s)" % (ok, info))
    print()

    print("=" * 72)
    print("汇总")
    print("=" * 72)
    for nm, v in results:
        print("  %-16s %s" % (nm, v))
    badn = [r for r in results if "不健壮" in r[1]]
    print()
    print("不健壮项: %d / %d" % (len(badn), len(results)))


if __name__ == "__main__":
    main()
