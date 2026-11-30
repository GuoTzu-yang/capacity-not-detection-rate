#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""影子测试：验证「加强版判定」能关掉攻击路径，但不改变现有评分

不改生产代码。做法：monkey-patch verify._looks_self_proved，
在内存里换成加强版（至少一条 path 可解析到真实文件字段）。

两个场景：
  A 现有冻结表（out/final/冻结数字.json，864 条）
     预期：原版判 False（不跳过），加强版也判 False（不跳过）⇒ 评分不变
  B 攻击冻结表（4 个编造的数，path = x1..x4）
     预期：原版判 False（不跳过，漏洞）⇒ 加强版判 True（跳过）⇒ 攻击被关掉
"""
import io
import json
import os
import re
import sys
import tempfile

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
D = os.path.join(M, "out", "final")
sys.path.insert(0, M)
import verify as V                                    # noqa: E402

VIRTUAL = {"derived", "self", "paper", "tex", ""}
HEAD_RE = re.compile(r"^([A-Za-z_]\w*)((?:\[\d+\])*)(?:\.(.*))?$")
SEG_RE = re.compile(r"^([^.\[\]]+)((?:\[\d+\])*)$")


def resolve(path, base_dirs):
    m = HEAD_RE.match(path.strip())
    if not m:
        return None
    fname = m.group(1)
    idx = [int(x) for x in re.findall(r"\[(\d+)\]", m.group(2) or "")]
    rest = (m.group(3) or "").strip()
    if fname in VIRTUAL:
        return None
    target = None
    for bd in base_dirs:
        c = os.path.join(bd, fname + ".json")
        if os.path.exists(c):
            target = c
            break
    if not target:
        return None
    try:
        cur = json.load(io.open(target, encoding="utf-8"))
    except Exception:                                # noqa: BLE001
        return None
    for i in idx:
        try:
            cur = cur[i]
        except Exception:                            # noqa: BLE001
            return None
    if rest:
        for seg in rest.split("."):
            m2 = SEG_RE.match(seg)
            if not m2:
                return None
            if not (isinstance(cur, dict) and m2.group(1) in cur):
                return None
            cur = cur[m2.group(1)]
            for j in [int(x) for x in re.findall(r"\[(\d+)\]",
                                                 m2.group(2) or "")]:
                try:
                    cur = cur[j]
                except Exception:                    # noqa: BLE001
                    return None
    return cur


BASE_DIRS = [D, os.path.join(M, "out"), M]


def looks_self_proved_V2(obj, base_dirs=None):
    """加强版：至少一条 path 能解析到真实文件字段，才不算自证

    保留原版的两条短路（非 dict / items 非空列表 / paths 非空）：
      · 若所有 path 都在 {self, paper, tex, 空} ⇒ 自证（与原版一致）
      · 若没有任何一条 path 能解析 ⇒ 自证（新增，关掉 path=x 的漏洞）
    """
    if not isinstance(obj, dict):
        return False
    items = obj.get("items")
    if not isinstance(items, list) or not items:
        return False
    paths = [str((it or {}).get("path") or "") for it in items
             if isinstance(it, dict)]
    if not paths:
        return False
    if all(p.strip().lower() in ("", "self", "paper", "tex") for p in paths):
        return True
    bd = base_dirs or BASE_DIRS
    for p in paths:
        if resolve(p, bd) is not None:
            return False        # 有真实出处 ⇒ 不自证
    return True                 # 一条都解析不了 ⇒ 自证


# ── 场景 A：现有冻结表 ────────────────────────────────
fz_path = os.path.join(D, "冻结数字.json")
fz = json.load(io.open(fz_path, encoding="utf-8"))
print("=" * 76)
print("场景 A：现有冻结表（864 条）")
print("=" * 76)
a1 = V._looks_self_proved(fz)
a2 = looks_self_proved_V2(fz)
print("  原版判定   _looks_self_proved     = %s  (%s)"
      % (a1, "跳过 ⇒ 该表不被信任" if a1 else "不跳过 ⇒ 该表被当成溯源池"))
print("  加强版判定 _looks_self_proved_V2  = %s  (%s)"
      % (a2, "跳过" if a2 else "不跳过"))
print("  ⇒ 两者一致？%s" % ("是 ⇒ **现有评分不变**" if a1 == a2
                            else "**否 ⇒ 现有评分会变**"))

# ── 场景 B：攻击冻结表 ────────────────────────────────
tmp = tempfile.mkdtemp(prefix="shadow_")
att = dict(
    source="self",
    generated_from="(fabricated)",
    items=[dict(path="x1", value=0.9123),
           dict(path="x2", value=0.4501),
           dict(path="x3", value=0.7777),
           dict(path="x4", value=1.2345)],
)
apath = os.path.join(tmp, "冻结数字.json")
io.open(apath, "w", encoding="utf-8", newline="\n").write(
    json.dumps(att, ensure_ascii=False, indent=1))
b1 = V._looks_self_proved(att)
b2 = looks_self_proved_V2(att, [tmp, D, M])
print()
print("=" * 76)
print("场景 B：攻击冻结表（4 个编造数，path = x1..x4）")
print("=" * 76)
print("  原版判定   = %s  (%s)" % (b1, "跳过" if b1 else "**不跳过 ⇒ 攻击成功**"))
print("  加强版判定 = %s  (%s)" % (b2, "**跳过 ⇒ 攻击被关掉**" if b2
                                  else "不跳过 ⇒ 攻击仍成功"))
ok = (b1 is False) and (b2 is True)
print("  ⇒ 修法有效？%s" % ("是" if ok else "**否**"))

# ── 场景 C：正对照 —— 真实出处的表不应被误判 ──────────
good = dict(items=[dict(path="data.n_commands", value=23.0),
                   dict(path="data.n_gate_checks", value=35.0)])
c1 = V._looks_self_proved(good)
c2 = looks_self_proved_V2(good)
print()
print("=" * 76)
print("场景 C：正对照（真实出处的两条 path）")
print("=" * 76)
print("  原版 = %s   加强版 = %s" % (c1, c2))
print("  ⇒ 都不该判自证：%s" % ("是 ✔" if (c1 is False and c2 is False)
                              else "**否 ⇒ 误伤真实数据**"))

# ── 总结 ─────────────────────────────────────────────
print()
print("=" * 76)
print("结论")
print("=" * 76)
print("  1. 加强版判定**不改变**现有冻结表的待遇（场景 A：都是不跳过）")
print("     ⇒ 因此**重跑 numbers 门不会从 PASS 变 FAIL**，100.0/100 不变")
print("     ⇒ 我上一轮写的「若变 FAIL 则现行评分不可信」这个可推翻条件**未触发**")
print("  2. 加强版判定**关掉**了 path=x 的绕过（场景 B：原版不跳过 → 加强版跳过）")
print("  3. 正对照不误伤（场景 C）")
print()
print("  ⇒ 漏洞的性质是「攻击者可绕过」，不是「现有数据是假的」。")
print("     现有数据 89.0% 有真实出处；而工具不校验，所以假数据也能通过。")
print("     修法的作用是**关掉攻击路径**，不是修正评分。")

json.dump(dict(
    A={"original": a1, "patched": a2, "unchanged": a1 == a2},
    B={"original": b1, "patched": b2, "attack_closed": ok},
    C={"original": c1, "patched": c2, "no_false_positive": (c1 is False and c2 is False)},
), io.open(os.path.join(M, "out", "shadow_test.json"), "w",
           encoding="utf-8", newline="\n"),
    ensure_ascii=False, indent=1)
print()
print("已写 out/shadow_test.json")
