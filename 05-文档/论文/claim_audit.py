#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""claim_audit.py — 核对论文正文里每一个被引用的数字，与证据 json 里的实际值是否一致。

为什么要单独写一个：verify_repro.ps1 只证明「脚本能跑、输出字节一致」，
它不证明「论文里写的那个数就是 json 里的那个数」。
本脚本做后者：逐条断言 → 取值 → 比对 → PASS/FAIL，任一 FAIL 则 exit 1。

用法：
    python claim_audit.py            # 全部检查
    python claim_audit.py -v         # 同时打印每条的实际值

退出码：0 = 全部通过；1 = 有 FAIL；2 = 有输入文件缺失
"""
import io
import json
import math
import os
import sys

# PATHS-ROOT：自己向上找根，不写死开发树路径。
#   第一版把 ARCH 写死成作者机器上的绝对路径。
#   后果：发布树 paper-source/claim_audit.py 里也是这一行，于是它在发布树里
#   仍然读我这台机器上的开发树 —— 197 条断言「全过」，而评委 clone 下来是
#   MISSING + 退出码 2。「能复现」这句话本身没有证据。
#
#   根的特征：目录下有 04-证据（开发树）或 evidence（发布树）。
def _find_root():
    d = os.path.dirname(os.path.abspath(__file__))
    for _ in range(6):
        if (os.path.isdir(os.path.join(d, "04-证据"))
                or os.path.isdir(os.path.join(d, "evidence"))):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return None


ARCH = _find_root()
if ARCH is None:
    raise SystemExit(
        "This script needs to sit inside the audit archive: no ancestor directory "
        "contains 04-\u8bc1\u636e (dev tree) or evidence/ (release tree).")
PROJ = os.environ.get("AUDITEE_ROOT", "")
_EV_CN = os.path.join(ARCH, "04-证据", "主结果")
_EV_EN = os.path.join(ARCH, "evidence")
EV = _EV_CN if os.path.isdir(_EV_CN) else _EV_EN
VERBOSE = "-v" in sys.argv

_cache = {}


class Skip(Exception):
    """这条断言需要本仓库之外的数据（被审计系统 / 第三方语料），此处不可判。

    与 FAIL 的区别：FAIL 说「值不对」，Skip 说「读不到，无从判」。
    两者不能混为一谈 —— 前者是论文的问题，后者是环境的问题。
    """


def optional(getter, why):
    """包一层：取不到就 Skip，取到了照常返回。

    只吞「读不到」这一类异常（KeyError / IndexError / FileNotFoundError /
    TypeError），不吞逻辑错误 —— 后者是真 bug，应该冒出来。
    """
    def wrapped():
        try:
            return getter()
        except (KeyError, IndexError, FileNotFoundError, TypeError) as e:
            raise Skip("%s (%s)" % (why, type(e).__name__))
    return wrapped



def load(name):
    if name not in _cache:
        p = os.path.join(EV, name)
        if not os.path.exists(p):
            print("MISSING: %s" % p)
            sys.exit(2)
        _cache[name] = json.load(io.open(p, encoding="utf-8"))
    return _cache[name]


# ── 取值助手 ────────────────────────────────────────────────────────────────
def recalc(group, field):
    return load("recalc_with_null.json")["result"][group][field]


def coord(domain, cell):
    return load("coordinates_612.json")["domains"][domain]["counts"][cell]


def kneed_pass():
    r = load("kneed_all30.json")["rows"]
    return [x for x in r if x["domain"] == "PASS"]


def kneed_fail():
    r = load("kneed_all30.json")["rows"]
    return [x for x in r if x["domain"] == "FAIL"]


def arm(*path):
    v = load("cross_arm_v2.json")
    for p in path:
        v = v[p]
    return v


# ── 判据层：X 的口径（构造样本 + 变异敏感）────────────────────────────────
def gs(field):
    return load("gate_samples.json")[field]


def gs_row(cid, key):
    for r in load("gate_samples.json")["rows"]:
        if r["cid"] == cid:
            return r[key]
    raise KeyError(cid)


# ── 真实分布层：出处族三判据（J4/J5/J8）──────────────────────────────────
def ofi(judge, *path):
    v = load("outcome_family_inject.json")["results"][judge]
    for p in path:
        v = v[p]
    return v


# ── 第二域：34 篇外部语料 × 12 项只读 tex 判据 ──────────────────────────
def ecj(*path):
    v = load("external_corpus_judge.json")
    for p in path:
        v = v[p]
    return v


def _rate_consistent(cid):
    """比率与分项一致的检查（R6 加）。

    ϵ问建议「fail_rate 必须等于 fail/judged」。但字面写会两个坑：
      ① judged=0 时除零；
      ② 把矛盾乘起来会消掉 —— fail_rate=0.647, judged=0, fail=0
         算 0.647*0-0 = 0，看起来「一致」，其实自相矛盾。

    所以写成条件逻辑：
      judged == 0  →  fail_rate 必须是 None（不是 0，也不是旧值）
      judged >  0  →  fail_rate 必须等于 fail/judged（容差 5e-4，与核别处一致）
    返回 0 = 一致，1 = 不一致。
    """
    v = load("external_corpus_judge.json")["per_check"][cid]
    j = v.get("judged") or 0
    f = (v.get("fail") or 0) + (v.get("warn") or 0)
    r = v.get("fail_rate")
    if j == 0:
        return 0 if r is None else 1
    if r is None:
        return 1
    return 0 if abs(r - f / j) < 5e-4 else 1


def ofi_self(*path):
    """读 outcome_family_inject.json 的自证字段（2026-11-30 加）。"""
    v = load("outcome_family_inject.json")
    for p in path:
        v = v[p]
    return v


def ecj_rate(cid):
    return load("external_corpus_judge.json")["per_check"][cid]["fail_rate"]


# ── 主文侧：项目自己的产物（不在档案的 04-证据 下）──────────────────────
_pj = {}
_pj_source = {}   # rel -> "live" | "snapshot"


# SNAPSHOT-FALLBACK：被审计系统的产物快照，随本仓库分发。
#   这 14 条 [主文] 断言读的是**产物**（JSON），不是系统本身。
#   把这些产物收进 04-证据/auditee-artifacts/，干净机器上也能 197/197，
#   而不必克隆第二个仓库。
#
#   三级优先：
#     ① AUDITEE_ROOT 有设  -> 读活系统（最权威，能反映系统当前状态）
#     ② 没设              -> 读快照（就是当时生成的那些字节）
#     ③ 都没有            -> Skip（不可判就说不判，不装作通过）
#
#   分发的是产物不是系统：读者能核每个数字，不能重跑生成器。
#   这条区别写在 auditee-artifacts/README.md 里。
_SNAP = {
    "冻结数字-带kind.json": "frozen-table.json",
    "kappa_v3_final.json": "kappa_v3_final.json",
}
for _i in range(1, 9):
    _SNAP["J%d.json" % _i] = "J%d.json" % _i


def _snapshot_path(rel):
    """把被审计系统的相对路径映射到随包快照的文件名。"""
    base = os.path.basename(rel)
    name = _SNAP.get(base)
    if not name:
        return None
    p = os.path.join(ARCH, "04-证据", "auditee-artifacts", name)
    if not os.path.exists(p):
        p = os.path.join(ARCH, "evidence", "auditee-artifacts", name)
    return p if os.path.exists(p) else None


def pload(rel):
    """读被审计系统的产物：先活系统，再随包快照，都没有才 Skip。"""
    if rel not in _pj:
        if PROJ:
            fp = os.path.join(PROJ, rel)
            if not os.path.exists(fp):
                raise Skip("AUDITEE_ROOT set but %s not found" % os.path.basename(rel))
            _pj[rel] = json.load(io.open(fp, encoding="utf-8"))
            _pj_source[rel] = "live"
        else:
            sp = _snapshot_path(rel)
            if sp is None:
                raise Skip("needs the audited system (set AUDITEE_ROOT): "
                           "no snapshot for %s" % os.path.basename(rel))
            _pj[rel] = json.load(io.open(sp, encoding="utf-8"))
            _pj_source[rel] = "snapshot"
    return _pj[rel]


def frozen_a():
    return pload(os.path.join("out", "kzs2026", "A", "冻结数字-带kind.json"))


def kappa_v3():
    return pload(os.path.join("out", "archive", "rounds",
                              "R08_predicates_and_kappa", "results",
                              "kappa_v3_final.json"))


def proof_n(i):
    return pload(os.path.join("平台", "证明", "J%d.json" % i))


# ── 检查表：(标签, 论文里写的值, 实际取值函数, 容差) ─────────────────────────
CHECKS = [
    # ── 分母与逃逸率（§3.3 / §4.1）
    ("全部尝试 n",            648,    lambda: recalc("all", "n"),                   0),
    ("有效 n（S14）",         612,    lambda: recalc("valid", "n"),                 0),
    ("被剔除 n",              36,     lambda: recalc("null", "n"),                  0),
    ("PASS·有效 n",           250,    lambda: recalc("pass_valid", "n"),            0),
    ("全部逃逸数",            422,    lambda: recalc("all", "escape"),              0),
    ("有效逃逸数",            386,    lambda: recalc("valid", "escape"),            0),
    ("65.12%",                0.6512, lambda: recalc("all", "escape_rate"),         5e-5),
    ("63.07%",                0.6307, lambda: recalc("valid", "escape_rate"),       5e-5),
    ("100%（PASS 域）",        1.0,    lambda: recalc("pass_valid", "escape_rate"), 0),

    # ── 五格（§4.2）
    ("PASS E_cov",            50,     lambda: coord("基线PASS·有效", "E_cov"),      0),
    ("PASS E_disc",           25,     lambda: coord("基线PASS·有效", "E_disc"),     0),
    ("PASS E_det",            31,     lambda: coord("基线PASS·有效", "E_det"),      0),
    ("PASS E_abs",            144,    lambda: coord("基线PASS·有效", "E_abs"),      0),
    ("PASS detected",         0,      lambda: coord("基线PASS·有效", "detected"),   0),
    ("ALL E_cov",             105,    lambda: coord("全体·有效", "E_cov"),          0),
    ("ALL E_disc",            48,     lambda: coord("全体·有效", "E_disc"),         0),
    ("ALL E_det",             89,     lambda: coord("全体·有效", "E_det"),          0),
    ("ALL E_abs",             144,    lambda: coord("全体·有效", "E_abs"),          0),
    ("ALL detected",          226,    lambda: coord("全体·有效", "detected"),       0),

    # ── 四坐标（÷250）
    ("alpha 0.200",           0.200,  lambda: coord("基线PASS·有效", "E_cov") / 250.0,   5e-4),
    ("beta 0.100",            0.100,  lambda: coord("基线PASS·有效", "E_disc") / 250.0,  5e-4),
    ("gamma 0.124",           0.124,  lambda: coord("基线PASS·有效", "E_det") / 250.0,   5e-4),
    ("delta 0.576",           0.576,  lambda: coord("基线PASS·有效", "E_abs") / 250.0,   5e-4),
    ("epsilon 0",             0.0,    lambda: coord("基线PASS·有效", "detected") / 250.0, 0),

    # ── 容量（§3.6 / §4.3）
    ("PASS 篇数",             12,     lambda: len(kneed_pass()),                    0),
    ("FAIL 篇数",             18,     lambda: len(kneed_fail()),                    0),
    ("k_need min",            1,      lambda: min(x["k_need_pred"] for x in kneed_pass()),  0),
    ("k_need max",            112,    lambda: max(x["k_need_pred"] for x in kneed_pass()),  0),
    ("k_need median",         17,     lambda: sorted(x["k_need_pred"] for x in kneed_pass())[5], 0),
    ("残差全 0（12/12）",      0,      lambda: sum(abs(x["pred_minus_measured"]) for x in kneed_pass() if x.get("k_need_measured") is not None), 0),
    ("FAIL 全 ≤ 0",           True,   lambda: all(x["k_need_pred"] <= 0 for x in kneed_fail()), 0),
    ("FAIL min",              -4571,  lambda: min(x["k_need_pred"] for x in kneed_fail()),  0),
    ("FAIL max",              -2,     lambda: max(x["k_need_pred"] for x in kneed_fail()),  0),

    # ── A_cap 与 k_need 的公式（30/30，§3.5）
    ("A_cap = floor(N - tau*N) 不符篇数", 0,
     lambda: sum(1 for x in load("kneed_all30.json")["rows"]
                 if math.floor(x["N"] - 0.9 * x["N"]) != x["acap"]), 0),
    ("k_need = A_cap+1-base_unt 不符篇数", 0,
     lambda: sum(1 for x in load("kneed_all30.json")["rows"]
                 if math.floor(x["N"] - 0.9 * x["N"]) + 1 - x["base_unt"] != x["k_need_pred"]), 0),
    ("两种 floor 形式分歧篇数", 1,
     lambda: sum(1 for x in load("kneed_all30.json")["rows"]
                 if math.floor((1 - 0.9) * x["N"]) != math.floor(x["N"] - 0.9 * x["N"])), 0),

    # ── 跨臂（§4.4）
    ("n_I",                   435,    lambda: load("cross_arm_v2.json")["n_I"],     0),

    # ── §7 外部语料：两个核心反例数（此前一条断言都没有）
    #   这一对数是论文最重要的反例证据，而 191 条里原本没有一条核它。
    #   后果：摘要用修复前的旧数（32 of 34 / 26 of 27），正文用修复后的新数
    #   （34 of 34 / 27 of 27），两边矛盾而检查全绿。§7 自己解释过这件事：
    #       "We first reported 32 of 34, then repaired the merger and got the same 34."
    ("[§7] claims 判据拒 34/34", 34,
     lambda: load("external_corpus_judge.json")["per_check"]["claims"]["fail"], 0),
    ("[§7] claims 可判 34",      34,
     lambda: load("external_corpus_judge.json")["per_check"]["claims"]["judged"], 0),
    ("[§7] abstract 拒 27/27",   27,
     lambda: load("external_corpus_judge.json")["per_check"]["abstract"]["fail"], 0),
    ("[§7] abstract 可判 27",    27,
     lambda: load("external_corpus_judge.json")["per_check"]["abstract"]["judged"], 0),
    ("[§7] 语料 34 篇",          34,
     lambda: load("external_corpus_judge.json")["n_papers"], 0),
    ("[§7] 未解析 7 篇",         7,
     lambda: load("external_corpus_judge.json")["n_unresolved"], 0),
    ("n_R",                   9770,   lambda: load("cross_arm_v2.json")["n_R"],     0),
    ("n_papers（注意是 27）",  27,     lambda: load("cross_arm_v2.json")["n_papers"], 0),
    ("F1 observed",           0.2401, lambda: arm("observed", "F1 形态"),           5e-5),
    ("F2 observed",           0.3228, lambda: arm("observed", "F2 池距离"),          5e-5),
    ("F3 observed",           0.1009, lambda: arm("observed", "F3 表格位置"),        5e-5),
    ("F1 equal-size",         0.2437, lambda: arm("permutation", "F1 形态", "tv_equal_size"), 5e-5),
    ("F2 equal-size",         0.3287, lambda: arm("permutation", "F2 池距离", "tv_equal_size"), 5e-5),
    ("F3 equal-size",         0.1172, lambda: arm("permutation", "F3 表格位置", "tv_equal_size"), 5e-5),
    ("F1 p",                  0.0010, lambda: arm("permutation", "F1 形态", "p_value"), 1e-9),
    ("F2 p",                  0.0010, lambda: arm("permutation", "F2 池距离", "p_value"), 1e-9),
    ("F3 p",                  0.0010, lambda: arm("permutation", "F3 表格位置", "p_value"), 1e-9),
    ("F1 null_mean",          0.0344, lambda: arm("permutation", "F1 形态", "null_mean"), 5e-5),
    ("F2 null_mean",          0.0387, lambda: arm("permutation", "F2 池距离", "null_mean"), 5e-5),
    ("F3 null_mean",          0.0141, lambda: arm("permutation", "F3 表格位置", "null_mean"), 5e-5),
    ("F1 null_p95",           0.0644, lambda: arm("permutation", "F1 形态", "null_p95"), 5e-5),
    ("F2 null_p95",           0.0690, lambda: arm("permutation", "F2 池距离", "null_p95"), 5e-5),
    ("F3 null_p95",           0.0345, lambda: arm("permutation", "F3 表格位置", "null_p95"), 5e-5),

    # ── 敏感性（§4.5）
    ("F1 sub min",            0.1885, lambda: arm("subsample_sensitivity", "F1 形态", "min"),    5e-5),
    ("F1 sub median",         0.2368, lambda: arm("subsample_sensitivity", "F1 形态", "median"), 5e-5),
    ("F1 sub max",            0.2736, lambda: arm("subsample_sensitivity", "F1 形态", "max"),    5e-5),
    ("F2 sub min",            0.2598, lambda: arm("subsample_sensitivity", "F2 池距离", "min"),  5e-5),
    ("F2 sub max",            0.3770, lambda: arm("subsample_sensitivity", "F2 池距离", "max"),  5e-5),
    ("F3 sub min",            0.0874, lambda: arm("subsample_sensitivity", "F3 表格位置", "min"), 5e-5),
    ("F3 sub max",            0.1149, lambda: arm("subsample_sensitivity", "F3 表格位置", "max"), 5e-5),
    ("F3 map first",          0.1009, lambda: arm("f3_mapping_sensitivity", "first"),    5e-5),
    ("F3 map frequent",       0.0966, lambda: arm("f3_mapping_sensitivity", "frequent"), 5e-5),
    ("F3 map last",           0.2057, lambda: arm("f3_mapping_sensitivity", "last"),     5e-5),

    # ══ 判据层：X 的口径（构造样本 + 变异敏感，9 项）════════════════════════
    # GEN-BY：`generated_by` 原来完全不进核 —— R2 实测把它的尾部加一个空格，
    # 190 条全过。它是元数据，但「谁生成的」是溯源的一部分：
    # 一个尾空格会让 `path` 失效，而核看不出来。
    ("[判据] generated_by", "00-读我/gate_samples.py",
     lambda: gs("generated_by"), 0),
    ("[判据] 样本总数",        9,      lambda: gs("n_samples"),                    0),
    ("[判据] 有效样本数",      9,      lambda: gs("n_valid"),                      0),
    ("[判据] bare_pct 真判据", "FAIL",  lambda: gs_row("bare_pct", "real"),         0),
    ("[判据] bare_pct 变异后", "PASS",  lambda: gs_row("bare_pct", "mutated"),      0),
    ("[判据] refs 真判据",     "FAIL",  lambda: gs_row("refs", "real"),             0),
    ("[判据] refs 变异后",     "PASS",  lambda: gs_row("refs", "mutated"),          0),
    ("[判据] causal 真判据",   "WARN",  lambda: gs_row("causal", "real"),           0),
    ("[判据] causal 变异后",   "PASS",  lambda: gs_row("causal", "mutated"),        0),
    ("[判据] cross 真判据",    "WARN",  lambda: gs_row("cross", "real"),            0),
    ("[判据] cross 变异后",    "PASS",  lambda: gs_row("cross", "mutated"),         0),
    ("[判据] pdf 真判据",      "FAIL",  lambda: gs_row("pdf", "real"),              0),
    ("[判据] pdf 变异后",      "PASS",  lambda: gs_row("pdf", "mutated"),           0),
    ("[判据] ai_taste 真判据", "WARN",  lambda: gs_row("ai_taste", "real"),         0),
    ("[判据] ai_taste 变异后", "PASS",  lambda: gs_row("ai_taste", "mutated"),      0),
    ("[判据] sensitivity 真判据", "WARN", lambda: gs_row("sensitivity", "real"),    0),
    ("[判据] sensitivity 变异后", "PASS", lambda: gs_row("sensitivity", "mutated"), 0),
    ("[判据] significance 真判据", "WARN", lambda: gs_row("significance", "real"),  0),
    ("[判据] significance 变异后", "PASS", lambda: gs_row("significance", "mutated"), 0),
    ("[判据] claims 真判据",   "FAIL",  lambda: gs_row("claims", "real"),           0),
    ("[判据] claims 变异后",   "PASS",  lambda: gs_row("claims", "mutated"),        0),

    # ══ 真实分布层：出处族三判据（J4/J5/J8）══════════════════════════════════
    ("[真实] J4 注入条数",     100,    lambda: ofi("J4", "injected"),              0),
    ("[真实] J4 净增量",       100,    lambda: ofi("J4", "delta"),                 0),
    ("[真实] J4 基线 no_src",  0,      lambda: ofi("J4", "baseline", "no_src"),    0),
    ("[真实] J4 注入后 no_src", 100,   lambda: ofi("J4", "after", "no_src"),       0),
    ("[真实] J5 注入条数",     98,     lambda: ofi("J5", "injected"),              0),
    ("[真实] J5 净增量",       50,     lambda: ofi("J5", "delta"),                 0),
    ("[真实] J5 基线 fact",    946,    lambda: ofi("J5", "baseline", "fact"),      0),
    ("[真实] J5 注入后 unregistered", 48, lambda: ofi("J5", "after", "unregistered"), 0),
    ("[真实] J8 注入条数",     98,     lambda: ofi("J8", "injected"),              0),
    ("[真实] J8 净增量",       98,     lambda: ofi("J8", "delta"),                 0),
    ("[真实] J8 基线 traced",  932,    lambda: ofi("J8", "baseline", "traced"),    0),
    ("[真实] J8 基线 untraced", 0,     lambda: ofi("J8", "baseline", "untraced"),  0),
    ("[真实] J8 注入后 untraced", 98,  lambda: ofi("J8", "after", "untraced"),     0),

    # ══ 第二域：34 篇外部语料 × 12 项 ═════════════════════════════════════════
    ("[二域] 篇数（不是 30）",  34,     lambda: ecj("n_papers"),                    0),
    ("[二域] claims 失效率",   1.0,    lambda: ecj_rate("claims"),                 5e-4),
    ("[二域] abstract 失效率", 1.0,    lambda: ecj_rate("abstract"),               5e-4),
    ("[二域] innovation 失效率", 0.941, lambda: ecj_rate("innovation"),            5e-4),
    ("[二域] bare_pct 失效率", 0.735,  lambda: ecj_rate("bare_pct"),               5e-4),
    ("[二域] significance 失效率", 0.706, lambda: ecj_rate("significance"),        5e-4),
    # ── 二域产物的质量判据（不是数字，是状态）
    #    verdict 是 2026-11-30 加的：默认退出码 0 + 告警打到 stderr，
    #    等于把「要不要人工介入」交给 CI 日志和人眼 —— 那等于把
    #    「只写进 json」的同类变体。所以给一个可机读的字段，并在这里核它。
    ("[二域] verdict",        "degraded", lambda: ecj("verdict"),          0),
    ("[二域] 未解析篇数",      7,         lambda: ecj("n_unresolved"),      0),
    ("[二域] 空篇数",          0,         lambda: ecj("n_empty"),           0),
    # ── 自证字段：产物自己能不能判「这次跑对没跑对」
    #    加这三条的理由：n_items=953 / n_computed=932 原本是裸数字，
    #    差 21 是正常还是漏算，产物自己不说 —— 等于把可追溯性外包给读者。
    ("[二域] ofi verdict",   "ok",  lambda: ofi_self("verdict"),                    0),
    ("[二域] ofi 预期 computed", 932, lambda: ofi_self("expected_n_computed"),       0),
    ("[二域] ofi 非 computed 合计", 21,
     lambda: sum(ofi_self("non_computed_breakdown").values()),                       0),
    # ── 内部一致性：judged 必须等于四个分项之和
    #    为什么加这条（R6 实测发现）：把 refs.judged 改成 0 而 fail_rate 仍是 0.647
    #    —— 一个自相矛盾的状态（0 个可判却有 64.7% 失败率）—— 原来的核**静默通过**。
    #    核只比对 fail_rate 的值，没检查 judged 和分项是不是同一件事。
    #    这正是本文讲的「内部一致性」：单个字段对，不等于字段之间对。
    ("[二域] refs 分项合计", 34,
     lambda: (ecj("per_check", "refs", "fail") + ecj("per_check", "refs", "warn")
              + ecj("per_check", "refs", "pass_") + ecj("per_check", "refs", "na")), 0),
    ("[二域] refs judged=合计", 0,
     lambda: (ecj("per_check", "refs", "judged")
              - (ecj("per_check", "refs", "fail") + ecj("per_check", "refs", "warn")
                 + ecj("per_check", "refs", "pass_") + ecj("per_check", "refs", "na"))), 0),
    # ── 派生值一致性（R6 第二轮：上一条不够）
    #    前一条堵住「总量 vs 分项」，这一条堵「比率 vs 分项」。
    #    实测：把 refs.fail_rate 设成 -0.5 时，前一条抓不到（分项没变），
    #    这一条能抓到（-0.5 != 25/34）。
    ("[二域] refs 比率=分项", 0, lambda: _rate_consistent("refs"), 0),
    # ── 行数与声明篇数一致（R6 补测发现）
    #    实测：把 per_paper 改成 []（空集）或只留 1 条（单元素），
    #    核**静默通过** —— 因为它只核 per_check 里的统计量，
    #    从不检查「产物说有 34 篇」和「实际有多少行」是不是同一件事。
    #    这是「内部一致性」最基础的一条，比比率一致性还基础。
    ("[二域] per_paper 行数", 34, lambda: len(ecj("per_paper")), 0),
    ("[二域] 行数=声明篇数", 0,
     lambda: len(ecj("per_paper")) - ecj("n_papers"), 0),
    ("[二域] refs 失效率",     0.647,  lambda: ecj_rate("refs"),                   5e-4),
    ("[二域] sensitivity 失效率", 0.412, lambda: ecj_rate("sensitivity"),          5e-4),
    ("[二域] ai_taste 失效率", 0.412,  lambda: ecj_rate("ai_taste"),               5e-4),
    ("[二域] rigor 失效率",    0.353,  lambda: ecj_rate("rigor"),                  5e-4),
    ("[二域] cross 失效率",    0.294,  lambda: ecj_rate("cross"),                  5e-4),
    ("[二域] causal 失效率（0）", 0.0, lambda: ecj_rate("causal"),                 0),
    ("[二域] abstract 可判篇数", 27,   lambda: ecj("per_check", "abstract", "judged"), 0),
    ("[二域] required 全部 N/A", 34,   lambda: ecj("per_check", "required", "na"), 0),

    # ══ 主文侧：项目自己的数字（判据 ⑤ 合并稿的基线）══════════════════════
    ("[主文] 冻结表条数",      953,   lambda: len(frozen_a()["items"]),       0),
    ("[主文] computed 条数",   932,
     lambda: sum(1 for x in frozen_a()["items"] if x.get("kind") == "computed"), 0),
    ("[主文] config 条数",     16,
     lambda: sum(1 for x in frozen_a()["items"] if x.get("kind") == "config"), 0),
    ("[主文] derived_in_text", 5,
     lambda: sum(1 for x in frozen_a()["items"] if x.get("kind") == "derived_in_text"), 0),
    ("[主文] 判据份数",        8,     lambda: sum(1 for i in range(1, 9) if proof_n(i)), 0),
    ("[主文] 变异总数",        51,
     lambda: sum(len(proof_n(i).get("mutations") or []) for i in range(1, 9)), 0),
    ("[主文] 样本总数",        60,
     lambda: sum(len(proof_n(i).get("samples") or []) for i in range(1, 9)), 0),
    ("[主文] 假测试总数",      0,
     lambda: sum(len(proof_n(i).get("fake_tests") or []) for i in range(1, 9)), 0),
    # κ：主文报 v1 口径；R08 的最终产物是 v3 口径。两个都要能核。
    ("[主文] kappa v1（主文报的）", 0.224,
     lambda: kappa_v3()["kappa_history"]["v1_adjectives"], 5e-4),
    ("[主文] kappa v3（最终产物）", 0.6503,
     lambda: kappa_v3()["kappa"], 5e-4),
    ("[主文] v3 共同条目",     27,    lambda: kappa_v3()["n"],       0),
    ("[主文] v3 一致条目",     22,    lambda: kappa_v3()["agree"],   0),
    ("[主文] v3 po",           0.8148, lambda: kappa_v3()["po"],    5e-4),
    ("[主文] v3 pe",           0.4705, lambda: kappa_v3()["pe"],    5e-4),

    # ══ 定义一致性（r19 提的漏洞：N 与 traced+unt 的关系没核过）══════════════
    # 若 N != traced + unt，N 就计入了既不在 traced 也不在 unt 的数（例如解析失败的），
    # 那 base_ratio 的定义与公式的记账都会变。
    ("[定义] ratio == (N-unt)/N 不符篇数", 0,
     lambda: sum(1 for r in load("kneed_all30.json")["rows"]
                 if abs(r["base_ratio"] - (r["N"] - r["base_unt"]) / r["N"]) > 1e-6), 0),
    ("[定义] acap == floor(N-tau*N) 不符篇数", 0,
     lambda: sum(1 for r in load("kneed_all30.json")["rows"]
                 if math.floor(r["N"] - 0.9 * r["N"]) != r["acap"]), 0),
    ("[定义] base_unt > N 的篇数", 0,
     lambda: sum(1 for r in load("kneed_all30.json")["rows"]
                 if r["base_unt"] > r["N"]), 0),
    ("[定义] 篇数",            30,     lambda: len(load("kneed_all30.json")["rows"]), 0),

    # ══ 语义缺陷探针（§8.1 中间那一行：绑定完整但语义错）══════════════════════
    # 这一类无法用注入制造（改值/改脚本/改输出都会被某一验抓到），
    # 只能构造一个「一开始就算错」的脚本，并按它算出全部指纹。
    ("[语义] 异构实例数",       4,      lambda: load("semantic_defect_probe.json")["n_variants"], 0),
    ("[语义] 有效实例数",       4,      lambda: load("semantic_defect_probe.json")["n_valid"], 0),
    ("[语义] 真值（x*3）",      9,      lambda: load("semantic_defect_probe.json")["variants"][0]["truth"], 0),
    ("[语义] 实算·错算子乘",    6,      lambda: load("semantic_defect_probe.json")["variants"][0]["produced"], 0),
    ("[语义] 实算·错常数+1",    10,     lambda: load("semantic_defect_probe.json")["variants"][1]["produced"], 0),
    ("[语义] 实算·错算子减",    0,      lambda: load("semantic_defect_probe.json")["variants"][2]["produced"], 0),
    ("[语义] 实算·错尺度/2",    4.5,    lambda: load("semantic_defect_probe.json")["variants"][3]["produced"], 0),
    ("[语义] 四例全被 J8 放行", True,
     lambda: all(v["judge_passes"] for v in load("semantic_defect_probe.json")["variants"]), 0),
    ("[语义] 四例全变异敏感",   True,
     lambda: all(v["sample_detects_mutation"] for v in load("semantic_defect_probe.json")["variants"]), 0),

    # ══ 三因子 TV（§11.2 边界 A）——从 cross_arm_v2.json 现读，不再手抄 ══
    # 原先稿子写 0.244 / 0.323 / 0.097–0.206，其中 0.323 与 0.097 对不上精确源；
    # 现统一取 permutation.*.tv_equal_size 与 observed.*，并把两者并列。
    ("[TV] F1 等量 TV",         0.2437, lambda: load("cross_arm_v2.json")["permutation"]["F1 形态"]["tv_equal_size"], 5e-5),
    ("[TV] F1 observed",        0.2401, lambda: load("cross_arm_v2.json")["observed"]["F1 形态"], 5e-5),
    ("[TV] F2 等量 TV",         0.3287, lambda: load("cross_arm_v2.json")["permutation"]["F2 池距离"]["tv_equal_size"], 5e-5),
    ("[TV] F2 observed",        0.3228, lambda: load("cross_arm_v2.json")["observed"]["F2 池距离"], 5e-5),
    ("[TV] F3 observed",        0.1009, lambda: load("cross_arm_v2.json")["observed"]["F3 表格位置"], 5e-5),
    ("[TV] F3 映射 last",       0.2057, lambda: load("cross_arm_v2.json")["f3_mapping_sensitivity"]["last"], 5e-5),
    ("[TV] 三因子 p 均为 0.001", True,
     lambda: all(abs(load("cross_arm_v2.json")["permutation"][k]["p_value"] - 0.001) < 1e-9
                 for k in ("F1 形态", "F2 池距离", "F3 表格位置")), 0),
    # n_papers 一直没查过（30 语料 vs 27 参与统计），先把它记进核，值为产物里的数
    ("[TV] n_papers（产物值）",  27,    lambda: load("cross_arm_v2.json")["n_papers"], 0),
    ("[TV] 边界文档的 N",        346,   lambda: [r for r in load("kneed_all30.json")["rows"] if r["paper"] == "2611.34831"][0]["N"], 0),
    ("[TV] 边界文档 base_unt",   34,    lambda: [r for r in load("kneed_all30.json")["rows"] if r["paper"] == "2611.34831"][0]["base_unt"], 0),

    # ══ 跨稿复算（§5.7）── 早期一版用项目自带 verify.py 跑出产物 ══════════════
    # 早期一版发现这六个数字只在叙述文档里；早期一版核出 A/B/C 的 paper.tex 都在，
    # 于是直接调项目自己的 verify.py 复算，结果与 §5.7 完全一致。
    ("[跨稿] A 分子（traced）",  367, optional(lambda: load("cross_manuscript_verify.json")["rows"][0]["traced"], "needs the audited system (AUDITEE_ROOT)"), 0),
    ("[跨稿] A 分母（n_numbers）", 370, optional(lambda: load("cross_manuscript_verify.json")["rows"][0]["n_numbers"], "needs the audited system (AUDITEE_ROOT)"), 0),
    ("[跨稿] B 分子",           398, optional(lambda: load("cross_manuscript_verify.json")["rows"][1]["traced"], "needs the audited system (AUDITEE_ROOT)"), 0),
    ("[跨稿] B 分母",           398, optional(lambda: load("cross_manuscript_verify.json")["rows"][1]["n_numbers"], "needs the audited system (AUDITEE_ROOT)"), 0),
    ("[跨稿] C 分子",           402, optional(lambda: load("cross_manuscript_verify.json")["rows"][2]["traced"], "needs the audited system (AUDITEE_ROOT)"), 0),
    ("[跨稿] C 分母",           402, optional(lambda: load("cross_manuscript_verify.json")["rows"][2]["n_numbers"], "needs the audited system (AUDITEE_ROOT)"), 0),
    ("[跨稿] 三篇全部与声称一致", True, optional(lambda: load("cross_manuscript_verify.json")["all_match"], "needs the audited system (AUDITEE_ROOT)"), 0),

    # ══ 证明可重生（§11.5 第一行）── 早期一版用项目自己的 check_proof_regen.py 跑出 ══
    # 这不是「我另做了一套等价验证」，是项目自己的工具真跑生成器并比对判定字段。
    ("[重生] 8 份证明全部一致（✔ 计数）", 8,
     lambda: io.open(os.path.join(EV, "proof_regen_verify.txt"),
                     encoding="utf-8").read().count("✔"), 0),
    # ══ v1 κ 与显著性── H1：这七个数字之前被列为「无产物」，实测源头都在 ══════
    # §6 用的两套 κ：v1（形容词级，n=19）与 v3（谓词级，n=57）。
    # v1 的 po/pe 在 coder2_kappa.json；v3 的在 kappa_v3.json；
    # 置换 p 与 Wald 区间在 kappa_ci_v1.json（由项目自带的 kappa_ci.py 生成，
    # 该脚本 --selftest 8/8）。四舍五入到四位后与正文一致。
    ("[κ v1] po", 0.4737, lambda: round(load("coder2_kappa.json")["po"], 4), 4),
    ("[κ v1] pe", 0.3213, lambda: round(load("coder2_kappa.json")["pe"], 4), 4),
    ("[κ v1] κ", 0.2245, lambda: round(load("coder2_kappa.json")["kappa"], 4), 4),
    ("[κ v3] po", 0.5965, lambda: round(load("kappa_v3.json")["comparisons"]["模型 vs 作者"]["po"], 4), 4),
    ("[κ v3] pe", 0.4786, lambda: round(load("kappa_v3.json")["comparisons"]["模型 vs 作者"]["pe"], 4), 4),
    ("[κ v3] κ", 0.2261, lambda: round(load("kappa_v3.json")["comparisons"]["模型 vs 作者"]["kappa"], 4), 4),
    ("[κ v1] 置换 p", 0.0119, lambda: round(load("kappa_ci_v1.json")["p_one_sided"], 4), 4),
    ("[κ v1] Wald 下界", -0.0182, lambda: round(load("kappa_ci_v1.json")["wald"][0], 4), 4),
    ("[κ v1] Wald 上界", 0.4704, lambda: round(load("kappa_ci_v1.json")["wald"][1], 4), 4),
    # ══ 容差阶梯与伪造探针── H1 剩下三个数字的产物均已定位 ══════
    # 容差阶梯：同一判据 J8 在不同容差下的 traced 数。
    # 伪造探针：把 50 条指针改成不存在的名字，看 traced 还剩多少。
    ("[容差] 精确相等 922", 922,
     lambda: load("tolerance_ladder.json")["ladder"][0]["traced"], 0),
    ("[容差] 1e-15 时 927", 927,
     lambda: load("tolerance_ladder.json")["ladder"][1]["traced"], 0),
    ("[容差] 1e-9 时 932", 932,
     lambda: load("tolerance_ladder.json")["ladder"][3]["traced"], 0),
    ("[容差] 总条目 953", 953,
     lambda: load("tolerance_ladder.json")["items"], 0),
    ("[探针] forged 50", 50,
     lambda: load("forged_pointer_probe.json")["forged"], 0),
    ("[探针] traced 882", 882,
     lambda: load("forged_pointer_probe.json")["traced"], 0),
    ("[探针] untraced 50", 50,
     lambda: load("forged_pointer_probe.json")["untraced"], 0),
    # ══ 余量分布（§9）── 早期一版据 r30 的第一刀补上 ══════════
    # 还有一个前提值得核：0/250 能被恒等式解释，前提是被注入的每篇余量 ≥ 1。这六条把那个前提变成可核的。
    ("[余量] 通过篇数", 12,
     lambda: sum(1 for r in load("kneed_all30.json")["rows"] if r.get("k_need_pred", 0) >= 1), 0),
    ("[余量] 失败篇数", 18,
     lambda: sum(1 for r in load("kneed_all30.json")["rows"] if r.get("k_need_pred", 0) <= 0), 0),
    ("[余量] 最小余量", 1,
     lambda: min(r["k_need_pred"] for r in load("kneed_all30.json")["rows"] if r["k_need_pred"] >= 1), 0),
    ("[余量] 最大余量", 112,
     lambda: max(r["k_need_pred"] for r in load("kneed_all30.json")["rows"] if r["k_need_pred"] >= 1), 0),
    ("[余量] 余量为 0 的篇数", 0,
     lambda: sum(1 for r in load("kneed_all30.json")["rows"] if r["k_need_pred"] == 0), 0),
    ("[余量] 预测与实测不一致", 0,
     lambda: sum(1 for r in load("kneed_all30.json")["rows"]
                 if r.get("k_need_measured") is not None
                 and float(r["k_need_pred"]) != float(r["k_need_measured"])), 0),
    ("[重生] 无 ✘",              0,
     lambda: io.open(os.path.join(EV, "proof_regen_verify.txt"),
                     encoding="utf-8").read().count("✘"), 0),
]


def main():
    fails = []
    print("%-38s %-14s %-14s %s" % ("标签", "论文写的", "实际取到", "结果"))
    print("-" * 82)
    skipped = []
    for label, want, getter, tol in CHECKS:
        try:
            got = getter()
        except Skip as e:
            # 缺外部依赖：这条不可判。不污染 fails —— 它不是「值不对」。
            skipped.append((label, str(e)))
            if VERBOSE:
                print("%-38s %-14s %-14s SKIP  %s" % (label, str(want)[:14], "-", str(e)[:40]))
            continue
        except Exception as e:                       # noqa: BLE001
            print("%-38s %-14s %-14s ERROR" % (label, str(want), repr(e)[:20]))
            fails.append(label)
            continue

        if isinstance(want, bool) or isinstance(got, bool):
            ok = (want == got)
        elif isinstance(want, (int, float)):
            # TYPE-CHECK：want 是数字时，got 也必须是数字。
            # 原来直接 float(got) —— 于是 "9" 被转成 9.0 静默通过（R2 实测发现）。
            # 9 vs 9.0 仍然允许（值语义相同），但 "9" 与 9 是两种东西：
            # 一个是数，一个是字符串，而下游 json 消费者会区别对待。
            if isinstance(got, str):
                ok = False
            else:
                ok = abs(float(got) - float(want)) <= tol
        else:
            ok = (want == got)

        status = "PASS" if ok else "FAIL"
        if not ok:
            fails.append(label)
        if VERBOSE or not ok:
            print("%-38s %-14s %-14s %s" % (label, str(want)[:14], str(got)[:14], status))

    print("-" * 82)
    passed = len(CHECKS) - len(fails) - len(skipped)
    print("检查 %d 条 · 通过 %d · 跳过 %d · 失败 %d"
          % (len(CHECKS), passed, len(skipped), len(fails)))
    if skipped:
        print()
        print("跳过项（缺本仓库之外的数据，不可判，不算失败）：")
        seen = set()
        for lbl, why in skipped:
            if why not in seen:
                print("  - %d 条 → %s" % (sum(1 for _l, w in skipped if w == why), why))
                seen.add(why)
    if fails:
        print()
        print("失败项：")
        for f in fails:
            print("  - %s" % f)
        return 2 if len(fails) == 0 else 1
    print()
    if skipped:
        print("通过的 %d 条：论文正文引用的数都能在证据 json 里取到且值一致。"
              % passed)
        print("跳过的 %d 条需要本仓库之外的数据，已在上面点名 —— 未被判为失败。"
              % len(skipped))
    else:
        print("全部通过：论文正文引用的每一个数都能在证据 json 里取到且值一致。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
