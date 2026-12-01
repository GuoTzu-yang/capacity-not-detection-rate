#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cross_manuscript_verify.py — 用项目自己的 verify.py 复算 §5.7 跨稿表的六个数字。

为什么要有这个脚本：
    做自足性评估时发现，§5.7 跨稿表里的 367/370、398/398、402/402
    **在项目产物里找不到 json 记录**，只在被审计系统的叙述文档里出现过。
    那是「无产物数字」，读者无法复算，只能相信那份文档。

早期一版核过：A/B/C 三篇的 paper.tex 与冻结表**都在**，
    于是可以直接调用项目自己的 `verify.py`（这是 objective 允许的
    「用项目自带工具」，不是改项目源码）把这三个数**重新算出来**。

本脚本做的事：
    1. 对 A/B/C 各调一次 `verify.py <paper.tex> --json`
    2. 断言 n_numbers − n_untraced 等于本文 §5.7 声称的分子
    3. 合并落盘到 04-证据/主结果/cross_manuscript_verify.json

失败时非零退出——**不能让一个对不上的数悄悄落盘**。
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import json
import os
import subprocess
import sys

ARCH = _root()
PROJ = os.environ.get("AUDITEE_ROOT", "")
OUT = os.path.join(_dir_of('evidence'), "cross_manuscript_verify.json")

# 本文 §5.7 声称的（分子, 分母）
CLAIMED = {
    "A": (367, 370),
    "B": (398, 398),
    "C": (402, 402),
}


def run_one(p):
    tex = os.path.join(PROJ, "out", "kzs2026", p, "paper.tex")
    if not os.path.exists(tex):
        return dict(paper=p, ok=False, why="paper.tex missing: %s" % tex)
    cp = subprocess.run([sys.executable, os.path.join(PROJ, "verify.py"), tex, "--json"],
                        capture_output=True, text=True, encoding="utf-8")
    raw = (cp.stdout or "").strip()
    if not raw:
        return dict(paper=p, ok=False, why="verify.py produced no json",
                    stderr=(cp.stderr or "")[:300])
    try:
        d = json.loads(raw)
    except Exception as e:                                   # noqa: BLE001
        return dict(paper=p, ok=False, why="bad json: %r" % (e,), raw=raw[:300])
    n, unt = d.get("n_numbers"), d.get("n_untraced", 0)
    traced = (n or 0) - (unt or 0)
    want = CLAIMED[p]
    match = (traced, n) == want
    return dict(paper=p, n_numbers=n, n_untraced=unt, traced=traced,
                ratio=d.get("traced_ratio"),
                claimed_num=want[0], claimed_den=want[1],
                matches_claim=match, verify_exit=cp.returncode,
                untraced_tokens=[u.get("token") for u in (d.get("untraced") or [])][:6])


def main():
    rows = [run_one(p) for p in ("A", "B", "C")]
    print("%-4s %8s %10s %10s %10s %s" % ("稿件", "分子", "分母", "声称", "一致", "verify 退出码"))
    print("-" * 66)
    all_ok = True
    for r in rows:
        if "traced" not in r:
            print("%-4s  %s" % (r["paper"], r.get("why")))
            all_ok = False
            continue
        ok = r["matches_claim"]
        all_ok = all_ok and ok
        print("%-4s %8d %10d %10s %10s %s" % (
            r["paper"], r["traced"], r["n_numbers"],
            "%d/%d" % (r["claimed_num"], r["claimed_den"]),
            "是" if ok else "**否**",
            r["verify_exit"]))

    # NO-DATA-NO-WRITE：一条数据都没拿到时，**不写 json**。
    # 理由：这个 json 是证据。拿不到数据就覆写它，等于把「我不知道」写成
    # 「我查过了，是否」—— 而那正是本论文 §10.2 控诉的错误形态。
    # 实测过：AUDITEE_ROOT 指向假路径时，旧代码把 all_match=false 写了进去，
    # 随后 claim_audit 的 7 条 [跨稿] 断言全部由通过转为失败。
    got_data = any("traced" in r for r in rows)
    if not got_data:
        print()
        print("SKIP: none of the three manuscripts could be read.")
        print("      Needs the audited system on AUDITEE_ROOT; %s left unchanged."
              % os.path.basename(OUT))
        print("      A missing input is not a failed check, and an unchanged artefact")
        print("      is better evidence than an overwritten one.")
        return 2

    out = dict(
        generated_by="02-方法/可重跑/cross_manuscript_verify.py",
        purpose=("用项目自带的 verify.py 复算 §5.7 跨稿表的六个数字；"
                 "早期一版发现它们原本只在叙述文档里，早期一版改为可复算"),
        command_template="python verify.py out/kzs2026/<P>/paper.tex --json",
        claimed_from="05-文档/论文/03-出处三级.md §5.7",
        rows=rows,
        all_match=all_ok,
    )
    json.dump(out, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print()
    print("三篇全部一致：%s" % ("是" if all_ok else "否"))
    print("[json] " + OUT)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
