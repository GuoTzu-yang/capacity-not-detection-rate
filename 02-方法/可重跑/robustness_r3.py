#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""robustness_r3.py — R3 异常输入（最后一维）。

R6 已经覆盖了「缺字段 / 类型错 / 负数 / 极大」，这一轮补四类**新**的：

    A. 空文件         0 字节
    B. BOM            UTF-8 BOM 开头 —— Windows 工具常加，io.open('utf-8') 读到的是 \\ufeff{
    C. 非法编码       GBK 存的中文（Python 用 utf-8 读会 UnicodeDecodeError）
    D. JSON 结构错    合法 JSON 但是数组不是对象（顶层类型不对）
    E. 非 JSON 文本   纯文本 / HTML

靶子用 claim_audit.py —— 它是最后的核，读多个证据 json。
每个 case 都改完就跑、立刻恢复。

判定：
    报错退出            → 健壮
    静默通过            → 不健壮（说清是哪一类）
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import json
import os
import shutil
import subprocess
import sys

PY = sys.executable
ARCH = _root()
EV = _dir_of('evidence')
AUDIT = os.path.join(_dir_of('paper_src'), "claim_audit.py")
VICTIM = os.path.join(EV, "gate_samples.json")


def run_audit():
    cp = subprocess.run([PY, AUDIT], capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=180)
    tail = "\n".join((cp.stdout or "").strip().split("\n")[-3:])
    return cp.returncode, tail


def probe_bytes(label, data, note=""):
    """把 victim 换成给定字节，跑核，判定，恢复。"""
    bak = VICTIM + ".r3bak"
    shutil.copy(VICTIM, bak)
    try:
        with open(VICTIM, "wb") as fh:
            fh.write(data)
        rc, tail = run_audit()
        verdict = "报错退出" if rc != 0 else "**静默通过**"
        print("[%s] %s" % (label, note))
        print("    %d 字节 · 退出码 %d" % (len(data), rc))
        err = [l.strip() for l in tail.split("\n") if l.strip()][:2]
        for l in err:
            print("      %s" % l[:110])
        print("    判定: %s" % verdict)
        return (label, rc, verdict)
    finally:
        shutil.move(bak, VICTIM)


def main():
    print("=" * 72)
    print("R3 异常输入：空 / BOM / 非法编码 / 结构错 / 非 JSON")
    print("=" * 72)
    print()

    orig = open(VICTIM, "rb").read()
    rc0, t0 = run_audit()
    print("[基线] %d 字节 · 退出码 %d" % (len(orig), rc0))
    print()

    results = []

    # ── A. 空文件
    results.append(probe_bytes("A 空文件", b"", "0 字节"))
    print()

    # ── B. BOM
    results.append(probe_bytes(
        "B BOM", b"\xef\xbb\xbf" + orig,
        "UTF-8 BOM 开头（Windows 工具常加）"))
    print()

    # ── C. 非法编码：用 GBK 编码原文
    try:
        gbk = orig.decode("utf-8").encode("gbk", errors="replace")
        results.append(probe_bytes(
            "C 非法编码", gbk, "GBK 字节（用 utf-8 读会报错）"))
    except Exception as e:
        print("[C] 构造失败: %s" % e)
    print()

    # ── D. 结构错：顶层是数组不是对象
    results.append(probe_bytes(
        "D 结构错", b'[{"cid": "x"}]\n', "合法 JSON，但顶层是数组"))
    print()

    # ── E. 非 JSON
    results.append(probe_bytes(
        "E 非 JSON", b"<html><body>404 Not Found</body></html>\n", "HTML"))
    print()

    # ── F. 合法 JSON 但顶层是 null
    results.append(probe_bytes("F null", b"null\n", "JSON null"))
    print()

    # 恢复确认
    rc1, _ = run_audit()
    print("[恢复后] %d 字节 · 退出码 %d" % (len(orig), rc1))
    print()

    print("=" * 72)
    print("汇总")
    print("=" * 72)
    for label, rc, v in results:
        print("  %-12s 退出码 %-3d %s" % (label, rc, v))
    silent = [r for r in results if "静默" in r[2]]
    print()
    print("静默通过: %d / %d" % (len(silent), len(results)))


if __name__ == "__main__":
    main()
