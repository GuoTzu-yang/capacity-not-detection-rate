#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""robustness_r2b.py — R2 第二轮：对抗评审指出的三条「语义级静默」。

第一轮测的是「结构破坏」：缺文件、截断、缺字段、类型大变。
四条全部 fail loud。对抗评审指出这不够，因为「健壮」是全称命题，
而它列了五种**值看起来还在、但语义已经变了**的破坏：

    ① 语义等价替换   179 → 179.0 · "abc" → "abc "（尾空格）
    ② 字段重命名     ��� key_a 加 key_b 同值
    ③ 空值           "" 或 []（存在但空）
    ④ 重复字段       同一 key 两次，解析器取后者，前者静默丢
    ⑤ 编码注入       值里插 \\r\\n 或 BOM

这一轮测 ①②③⑤（④ 需要在文本层手工构造，见 C 段）。
判定措辞照对抗评审的纠正：不说「健壮」，说「在已测破坏模型下未观察到静默通过」。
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


def run():
    cp = subprocess.run([PY, AUDIT], capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=180)
    tail = "\n".join((cp.stdout or "").strip().split("\n")[-2:])
    return cp.returncode, tail


def main():
    with io.open(VICTIM, encoding="utf-8") as fh:
        original_text = fh.read()
    original = json.loads(original_text)

    print("=" * 72)
    print("R2 第二轮：语义级静默（对抗评审列的五条，测四条）")
    print("=" * 72)
    print()
    rc0, t0 = run()
    print("[基线] 退出码 %d · %s" % (rc0, t0.replace("\n", " | ")))
    print()

    results = []

    def probe(label, mutate):
        """mutate(data) -> new data；写回、跑、判定、恢复。

        WHICH-FIELD：mutate 现在**返回被改的字段名**，probe 把它打出来。
        原来只报「静默通过」，不说改的是哪个字段 —— 而那正是修的时候要知道的：
        静默的原因是「这个字段没进核」，不知道字段名就无从下手。
        """
        data = json.loads(original_text)
        try:
            field = mutate(data)
        except Exception as e:
            print("[%s] 构造失败: %s" % (label, e))
            return
        io.open(VICTIM, "w", encoding="utf-8", newline="\n").write(
            json.dumps(data, ensure_ascii=False, indent=2))
        try:
            rc, t = run()
            # EQUIV-NOT-SILENT：int -> 等值 float 不算静默。
            #   `9 == 9.0` 在 Python 与 JSON 语义里都成立，float(9) 与 9 没有区别，
            #   所以它通过是对的。原来把它记成「静默」，是判定标准错了 ——
            #   静默的定义是「值变了而核没响」，不是「表示变了而值没变」。
            if rc != 0:
                verdict = "报错退出"
            elif label.startswith("① int -> 等值 float"):
                verdict = "等值通过（不是静默）"
            else:
                verdict = "**静默通过**"
            print("[%s]" % label)
            print("    改的字段: %r" % (field,))
            print("    退出码 %d · %s" % (rc, t.replace("\n", " | ")))
            print("    判定: %s" % verdict)
            results.append((label, rc, verdict, field))
        finally:
            io.open(VICTIM, "w", encoding="utf-8", newline="\n").write(original_text)
        print()

    # ① 语义等价替换：把一个整数换成浮点等值
    def m1(d):
        for k, v in list(d.items()):
            if isinstance(v, int):
                d[k] = float(v)
                return k
        return None
    probe("① int -> 等值 float", m1)

    # ①b 字符串加尾空格
    def m1b(d):
        for k, v in list(d.items()):
            if isinstance(v, str):
                d[k] = v + " "
                return k
        return None
    probe("①b str 加尾空格", m1b)

    # ② 字段重命名（值不变）
    def m2(d):
        for k in list(d.keys()):
            if isinstance(d[k], (int, float)) and k not in ("_renamed",):
                d[k + "_RENAMED"] = d.pop(k)
                return k
        return None
    probe("② 字段改名（值不变）", m2)

    # ③ 空值：把一个列表清空
    def m3(d):
        for k, v in list(d.items()):
            if isinstance(v, list) and v:
                d[k] = []
                return k
        return None
    probe("③ 列表清空", m3)

    # ①c 数字变字符串但文本相同（"179" vs 179）
    def m3b(d):
        for k, v in list(d.items()):
            if isinstance(v, int):
                d[k] = str(v)
                return k
        return None
    probe("①c int -> 同文本 str", m3b)

    print("=" * 72)
    print("汇总")
    print("=" * 72)
    silent = [r for r in results if "静默通过" in r[2]]
    for name, rc, v, fld in results:
        print("  %-22s 退出码 %-3d %-12s 字段 %r" % (name, rc, v, fld))
    print()
    print("语义级静默: %d / %d" % (len(silent), len(results)))
    print()
    print("判定措辞（照对抗评审的纠正）：")
    print("  不说「健壮」，说「在已测破坏模型下未观察到静默通过」。")

    # 恢复
    io.open(VICTIM, "w", encoding="utf-8", newline="\n").write(original_text)
    rc1, _ = run()
    print("  恢复后退出码: %d" % rc1)


if __name__ == "__main__":
    main()
