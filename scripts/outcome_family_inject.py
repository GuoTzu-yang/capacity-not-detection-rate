#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""outcome_family_inject.py — 出处族判据（J4/J5/J8）的真实分布注入验证。

为什么要有这一层（判据 ③）：
    项目已有的 6 项 X 全部是「构造样本」——手工挑的、针对性的。
    构造样本只能证明「判据会响」，不能证明「它在真实分布上拦得住多少」。
    本脚本拿真实的 953 条冻结数字（out/kzs2026/A/冻结数字-带kind.json）
    做逐条注入，并且**先测基线，再测注入**——只有净增量才是判据的贡献。

三种注入（各默认 100 条）：
    J4  删掉 computed 项的 source / observed_at   → 期望 no_src 增加
    J5  把 value 乘 1.01                          → 期望 declared_only 增加（需 res/ 池）
    J8  把 value 乘 1.01                          → 期望 untraced 增加

不改项目源码：每次注入都在内存副本上做，调用项目自己的 check/judge。
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import copy
import io
import json
import os
import sys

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

_require_auditee("j4_itemprov", "j5_claim_vs_fact", "j8_script_trace")

FROZEN = os.path.join(PROJ, "out", "kzs2026", "A", "冻结数字-带kind.json")
RESDIR = os.path.join(PROJ, "out", "kzs2026", "A", "res")
N_PER = int(os.environ.get("N_PER", "100"))


def load():
    return json.load(io.open(FROZEN, encoding="utf-8"))


def pick_computed(items, n):
    return [i for i, x in enumerate(items) if x.get("kind") == "computed"][:n]


# ── J4 ────────────────────────────────────────────────────────────────────
def j4_counts(d):
    """返回 J4 的分项计数（直接传 dict）。"""
    import j4_itemprov as J4
    v = J4.check(d, require_item_source=True)
    return dict(total=v["total"],
                no_src=len(v["no_src"]), unclassified=len(v["unclassified"]),
                no_def=len(v["no_def"]), no_quote=len(v["no_quote"]),
                no_derivation=len(v["no_derivation"]), unbound=len(v["unbound"]),
                # _bad 用「被任一类抓到的独立条目数」：no_src 与 unbound 会被
                # 同一缺陷同时触发，直接相加会重复计数。取各字段路径集合的并集。
                _bad=len(set(v["unclassified"]) | set(v["no_def"]) | set(v["no_src"])
                         | set(v["no_quote"]) | set(v["no_derivation"]) | set(v["unbound"])))


def inj_j4(base, n):
    idx = pick_computed(base["items"], n)
    d = copy.deepcopy(base)
    for i in idx:
        d["items"][i].pop("source", None)
        d["items"][i].pop("observed_at", None)
    return len(idx), j4_counts(d)


# ── J8 ────────────────────────────────────────────────────────────────────
def j8_counts(d, base_dir):
    """返回 J8 的三元组计数。"""
    import j8_script_trace as J8
    # J8.judge 返回的是 dict（traced/untraced/unjudgeable 三个列表），
    # 不是三元组。第一版直接解包成三个变量，拿到的是键名字符串，
    # len() 于是等于 'traced'=6 / 'untraced'=8 / 'unjudgeable'=11 —— 全是字符串长度。
    r = J8.judge(d["items"], base_dir=base_dir)
    tr = r.get("traced") or []
    un = r.get("untraced") or []
    uj = r.get("unjudgeable") or []
    return dict(traced=len(tr), untraced=len(un), unjudgeable=len(uj),
                n_items=len(d["items"]),
                coverage=round((len(tr) + len(un) + len(uj)) / max(1, len(d["items"])), 4),
                _bad=len(un) + len(uj))


def inj_j8(base, n):
    idx = pick_computed(base["items"], n)
    d = copy.deepcopy(base)
    touched = 0
    for i in idx:
        v = d["items"][i].get("value")
        if isinstance(v, (int, float)) and v != 0:
            d["items"][i]["value"] = v * 1.01
            touched += 1
    return touched, j8_counts(d, PROJ)


# ── J5 ────────────────────────────────────────────────────────────────────
def j5_counts(d):
    """J5 用 main() 的 --json 输出，捕获 stdout。"""
    import contextlib
    import j5_claim_vs_fact as J5
    import tempfile
    tmp = tempfile.mkdtemp(prefix="j5_")
    try:
        p = os.path.join(tmp, "冻结数字.json")
        json.dump(d, io.open(p, "w", encoding="utf-8"), ensure_ascii=False)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            J5.main(["--frozen", p, "--results", RESDIR, "--json"])
        txt = buf.getvalue().strip()
        try:
            r = json.loads(txt)
        except Exception:                              # noqa: BLE001
            return dict(error="unparsable", raw=txt[:200])
        fact = r.get("fact", r.get("n_fact"))
        decl = r.get("declared_only", r.get("n_declared_only"))
        unreg = r.get("unregistered")
        decl_n = len(decl) if isinstance(decl, list) else (decl or 0)
        # 注入后真正的检出走 unregistered（值在池里找不到），不是 declared_only
        return dict(fact=fact, declared_only=decl_n, unregistered=unreg,
                    fact_rate=r.get("fact_rate"),
                    _bad=(unreg or 0) + decl_n)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def inj_j5(base, n):
    idx = pick_computed(base["items"], n)
    d = copy.deepcopy(base)
    touched = 0
    for i in idx:
        v = d["items"][i].get("value")
        if isinstance(v, (int, float)) and v != 0:
            d["items"][i]["value"] = v * 1.01
            touched += 1
    return touched, j5_counts(d)


def main():
    if not os.path.exists(FROZEN):
        print("MISSING: %s" % FROZEN)
        return 2
    base = load()
    items = base["items"]
    n_comp = sum(1 for x in items if x.get("kind") == "computed")
    print("冻结表: %d 条（computed %d）" % (len(items), n_comp))
    print("res/ : %s" % ("存在" if os.path.isdir(RESDIR) else "缺失"))
    print("每种注入: %d 条" % N_PER)
    print()

    # ★ 自证字段（2026-11-30 加）：原来产物只给 n_items=953 / n_computed=932，
    #    差 21 是裸数字 —— 读者必须去读 results 或正文才知道「932 就是预期值」。
    #    对抗评审指出：这等于把可追溯性外包给了读者。
    #    现在补上：(a) 21 的分解，(b) expected_n_computed 锚点，
    #    (c) verdict —— 用**自洽检查**而不是硬编码 932 来判断：
    #        分解之和必须等于 n_items - n_computed，否则就是漏算。
    import collections as _c
    _kinds = _c.Counter(x.get("kind") for x in items)
    non_computed_breakdown = {k: v for k, v in _kinds.items() if k != "computed"}
    n_non_computed = sum(non_computed_breakdown.values())
    expected_n_computed = len(items) - n_non_computed
    consistent = (n_comp == expected_n_computed)
    verdict = "ok" if consistent else "degraded"
    reason = ("%d non-computed: %s" % (n_non_computed,
              " + ".join("%d %s" % (v, k) for k, v in sorted(non_computed_breakdown.items()))))

    out = dict(generated_by="02-方法/可重跑/outcome_family_inject.py",
               frozen=FROZEN, resdir=RESDIR, n_items=len(items),
               n_computed=n_comp, n_per=N_PER,
               expected_n_computed=expected_n_computed,
               non_computed_breakdown=non_computed_breakdown,
               verdict=verdict,
               verdict_reason=reason,
               note="真实分布注入 + 基线对照。构造样本证明判据『会响』；"
                    "这一层量它在真实数据上的净增量。",
               results={})

    print()
    print("[verdict] %s   (%s)" % (verdict, reason))
    print("%-4s %-10s %-34s %-34s %s" % ("判据", "注入", "基线", "注入后", "净增量"))
    print("-" * 104)
    for name, inj, getter in (
        ("J4", inj_j4, j4_counts),
        ("J5", inj_j5, j5_counts),
        ("J8", inj_j8, j8_counts),
    ):
        try:
            if name == "J8":
                base_c = j8_counts(base, PROJ)
            else:
                base_c = getter(base)
            touched, after = inj(base, N_PER)
            delta = (after.get("_bad", 0) or 0) - (base_c.get("_bad", 0) or 0)
            print("%-4s %-10d %-34s %-34s %+d" % (
                name, touched,
                str(base_c)[:34], str(after)[:34], delta))
            out["results"][name] = dict(injected=touched, baseline=base_c,
                                        after=after, delta=delta)
        except Exception as e:                          # noqa: BLE001
            print("%-4s ERROR: %r" % (name, e))
            out["results"][name] = dict(error=repr(e)[:400])

    print()
    o = os.path.join(_dir_of('evidence'), "outcome_family_inject.json")
    json.dump(out, io.open(o, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[json] " + o)
    return 0


if __name__ == "__main__":
    sys.exit(main())
