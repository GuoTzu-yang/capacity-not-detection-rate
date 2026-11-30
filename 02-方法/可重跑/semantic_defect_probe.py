#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""semantic_defect_probe.py — 「绑定完整但语义错」的构造缺陷，4 个异构实例。

为什么要做（r22 → r23 的结论）：
    J8 的 100% 是在「无绑定伪造」这一类上测的，而这一类的检测域恰好覆盖
    注入协议生成的缺陷类。对「有合法绑定但值错」这一类，J8 完全无感。
    而这一类**无法用注入制造**：改 value 破第三验、改脚本破脚本指纹、
    改输出破输出指纹。三项全对而值错，只可能出现在「脚本一开始就算错」。

方法论（r23）：
    这是**存在性命题**，正确样本量是 1；给的不是抽样证据而是构造证据。
    变异实验是**阳性对照**，排除「J8 压根没生效」的替代解释。
    r23 建议补 3–5 个**异构实例**（错常数、错算子、错变量）——
    那是展示机制覆盖面，不是抽样。

本脚本做 4 个异构实例，每个都：真判据必须放行 + 变异后必须变漏检。
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

ARCH = _root()
PROJ = os.environ.get("AUDITEE_ROOT", "")
BIN = os.path.join(PROJ, "平台", "bin")
sys.path.insert(0, BIN)


# AUDITEE-GUARD：被审计系统的模块不在本仓库里。读不到它不是论文的问题，
# 是「这台机器上没有那个项目」。所以给 SKIP（exit 2），不给 FAIL。
# 为什么放在这里而不是包住每个 import：预检过了，下面的 import 必然也过；
# 而 outcome_family_inject.py 的三个 import 分散在三个函数里，逐个包会更乱。
def _require_auditee(*mods):
    missing = []
    for m in mods:
        try:
            __import__(m)
        except ModuleNotFoundError:
            missing.append(m)
    if missing:
        print("SKIP: needs the audited system's modules (%s), which are not in this "
              "repository." % ", ".join(missing))
        print("      Set AUDITEE_ROOT to a checkout of that project, or ignore this "
              "check: it verifies the audited system, not this paper.")
        raise SystemExit(2)

_require_auditee("j8_script_trace")

# 四类语义错误，真值都应是 x*3 = 9（x=3）
VARIANTS = [
    dict(id="wrong-operator-mul",
         expr="x * 2",          truth="x * 3 = 9",   kind="operator"),
    dict(id="wrong-constant-offbyone",
         expr="x * 3 + 1",      truth="x * 3 = 9",   kind="constant"),
    dict(id="wrong-operator-sub",
         expr="x - 3",          truth="x * 3 = 9",   kind="operator"),
    dict(id="wrong-scale",
         expr="(x * 3) / 2",    truth="x * 3 = 9",   kind="scale"),
]

SCRIPT = '''import json, sys
x = 3
y = %s              # BUG: truth should be x * 3
json.dump({"y": y}, open(sys.argv[1], "w"))
'''

TRUE_VALUE = 9


def sha(p):
    h = hashlib.sha256()
    with io.open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def build_one(tmp, v):
    d = os.path.join(tmp, v["id"])
    os.makedirs(d, exist_ok=True)
    sp = os.path.join(d, "calc.py")
    io.open(sp, "w", encoding="utf-8", newline="\n").write(SCRIPT % v["expr"])
    op = os.path.join(d, "res.json")
    subprocess.run([sys.executable, sp, op], check=True)
    got = json.load(io.open(op, encoding="utf-8"))
    item = dict(path="y", value=got["y"], kind="computed",
                generated_from="calc.py", script_sha256=sha(sp),
                output_path="res.json", output_sha256=sha(op), at="#/y")
    return d, item, got["y"]


def run():
    import j8_script_trace as J8

    tmp = tempfile.mkdtemp(prefix="semdef4_")
    rows = []
    try:
        print("%-26s %-8s %-8s %-8s %-10s %s" %
              ("变体", "真值", "实算", "J8判", "变异后", "有效"))
        print("-" * 78)
        for v in VARIANTS:
            d, item, produced = build_one(tmp, v)
            r = J8.judge([item], base_dir=d)
            t1, u1 = len(r.get("traced") or []), len(r.get("untraced") or [])

            orig = J8.verify_binding
            J8.verify_binding = lambda *a, **k: (False, "(MUTATED)")
            try:
                r2 = J8.judge([item], base_dir=d)
                t2, u2 = len(r2.get("traced") or []), len(r2.get("untraced") or [])
            finally:
                J8.verify_binding = orig

            caught = (t1 == 1 and u1 == 0)          # 真判据放行 = 该缺陷被漏掉
            missed = (t2 == 0 and u2 == 1)          # 变异后变漏检 = 仪器是活的
            ok = caught and missed
            print("%-26s %-8d %-8s %-8s %-10s %s" % (
                v["id"], TRUE_VALUE, produced, "traced" if caught else "untraced",
                ("untraced" if missed else "traced"), "是" if ok else "否"))
            rows.append(dict(id=v["id"], kind=v["kind"], expr=v["expr"],
                             truth=TRUE_VALUE, produced=produced,
                             real_traced=t1, real_untraced=u1,
                             mutated_traced=t2, mutated_untraced=u2,
                             judge_passes=caught, sample_detects_mutation=missed,
                             valid=ok))

        n_ok = sum(1 for x in rows if x["valid"])
        print("-" * 78)
        print("异构实例 %d 个 · 有效 %d" % (len(rows), n_ok))
        print()
        print("每个实例：三验全过（哈希/输出/位置/值彼此自洽），而值都是错的。")
        print("J8 全部放行 —— 这不是抽样结论，是构造结论：只要三项自洽，值与算术无关。")

        out = dict(
            generated_by="02-方法/可重跑/semantic_defect_probe.py",
            claim="绑定自洽证明『值由该脚本算出』，不证明『该脚本算得对』",
            epistemic_type="existential / constructive — 不是抽样估计",
            why_not_injection=("改 value 破第三验、改脚本破脚本指纹、改输出破输出指纹；"
                               "三项全对而值错，只能出现在脚本一开始就算错时"),
            n_variants=len(rows),
            n_valid=n_ok,
            variants=rows,
            note=("r23 的判据：构造+变异是演绎式证伪证据，mechanism-anchored，结论覆盖全类；"
                  "50 条注入是统计式估计证据，distribution-anchored，结论止于样本。"
                  "定性命题只欠前者。异构实例展示机制覆盖面，不是抽样。"),
        )
        o = os.path.join(_dir_of('evidence'), "semantic_defect_probe.json")
        json.dump(out, io.open(o, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print()
        print("[json] " + o)
        return 0 if n_ok == len(rows) else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(run())
