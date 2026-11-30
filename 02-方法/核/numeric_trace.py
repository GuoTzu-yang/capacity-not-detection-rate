#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""numeric_trace —— 数值溯源核（本档案自带，零外部项目依赖）。

来源：原工程 verify.py，按 ast 定位程序化提取（非手抄）。
只保留本研究实际调用的 13 个符号；CLI / selftest / 冻结表互检
等插件侧集成全部剥离。

核心判据（**未改动一个字**）：
  a 可被 b 解释  ⇔  round(b, decimals(a)) == a
  decimals 取论文**写出来的**位数，不取 float 的 repr。

提取区间：SKIP_PATTERNS(L29-L33)、PLAUSIBLE_META(L35-L35)、_strip_noise(L38-L62)、_blank_multiline_args(L65-L79)、extract_numbers(L82-L147)、_decimals(L150-L159)、_written_decimals(L162-L186)、_near(L189-L222)、collect_output_numbers(L223-L246)、trace(L249-L268)、_looks_self_proved(L271-L290)、load_outputs(L293-L323)、report(L326-L336)
"""
from __future__ import annotations

import json
import os
import re

SKIP_PATTERNS = [
    r"\\section", r"\\subsection", r"\\label", r"\\ref", r"\\cite",
    r"\\bibitem", r"\\begin", r"\\end", r"\\usepackage", r"\\documentclass",
    r"\\includegraphics", r"\\caption", r"\\item",
]

PLAUSIBLE_META = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 16, 24, 30, 31, 365}

def _strip_noise(line: str) -> str:
    """剥掉版式命令，但**不整行丢弃**。

    第 110 轮（红队 F1 的连带发现）：原来只要行里出现 `\\begin`/`\\end`
    这类命令，整行就被返回空串。于是
      · 单行 tex（整个正文和 `\\begin{document}` 在同一行）→ 0 个候选
        → 溯源率 100% → 空洞通过；
      · 正文里提到 `\\begin{itemize}` 的段落 → 整段数字不受检查。
    现在的做法：把命令及其参数换成空格，行里若还剩内容就继续抽取。
    """
    s = line
    for pat in SKIP_PATTERNS:
        # 带参数的形态：\cmd{...} / \cmd[...]{...}
        s = re.sub(pat + r"\*?(?:\[[^\]]*\])?\{[^{}]*\}", " ", s)
        # 裸命令形态
        s = re.sub(pat + r"\*?", " ", s)
    if not re.search(r"[0-9]", s):
        return ""
    # LaTeX 的区间写法 0.19--0.57 / 1965--1970：`--` 是破折号不是减号。
    # 不处理时，正则会在 "0.19--0.57" 里抽出 "0.19" 和 "-0.57"，
    # 后一个是幻觉数（原文并没有 -0.57 这个值）。
    s = re.sub(r"(?<=[\d.])--(?=[\d.])", " ", s)
    s = re.sub(r"(?<=[\d.])\u2013(?=[\d.])", " ", s)      # en dash
    s = re.sub(r"(?<=[\d.])\u2014(?=[\d.])", " ", s)      # em dash
    return s

def _blank_multiline_args(text: str) -> str:
    r"""把**跨行**的 \cmd{...} 参数抹成等长空格，保留换行。

    为什么要这一步：`extract_numbers` 逐行处理，而
    `\geometry{a4paper, left=3.0cm, right=3.0cm,\n  top=2.8cm, ...}`
    的闭合括号在下一行，所以单行正则永远匹配不上，`2.8` 就被当成
    「论文里的一个数」报无出处 —— 那是版面参数，不是主张。
    抹成空格而不是删除：行号与列位置不变，报错上下文仍然对得上。
    """
    def _repl(m):
        head, inner = m.group(1), m.group(2)
        return head + "{" + re.sub(r"[^\n]", " ", inner) + "}"

    return re.sub(r"(\\[a-zA-Z]+\*?(?:\[[^\]]*\])?)\{((?:(?!\{|\})[\s\S])*)\}",
                  _repl, text)

def extract_numbers(text: str, skip_meta: bool = True) -> list[tuple[str, str]]:
    """抽出 (原始字符串, 行) —— 保留原文以便报错时定位。"""
    out = []
    # 前导区（\begin{document} 之前）全是宏定义与版面参数：
    # \definecolor{ink}{HTML}{8A3324}、\@startsection{-2.4ex\@plus…}、
    # \geometry{top=2.8cm}。它们不是论文主张，先整段切掉再数。
    # 保留行数：用等量空行替换，报错时的行号仍指得回去。
    m = re.split(r"(\\begin\{document\})", text, maxsplit=1)
    if len(m) == 3:
        head, _mark, body = m
        text = re.sub(r"[^\n]", " ", head) + _mark + body
    # 参考文献条目里的卷期页码没有计算出处，也不该有（第 110 轮，红队 F2 的一半）：
    # 27(2)、97--111、arXiv:2211.09527 是文献元数据，不是本论文的结果。
    # 把它们整段抹掉，而不是记成「未溯源」——否则每篇有引用的论文都被扣分。
    text = re.sub(r"\\begin\{thebibliography\}.*?\\end\{thebibliography\}",
                  " ", text, flags=re.S)
    # 表格列宽这类**版式参数**不是主张：\begin{tabular}{@{}llL{8.4cm}@{}}
    # 里的 8.4 若是被当数字，每篇有自定义列宽的论文都被扣分（第 111 轮）。
    for _env in ("tabular", "array", "tabularx"):
        text = re.sub(r"\\\\begin\\{" + _env + r"\\}\\{[^{}]*\\}", " ",
                      text)
    # 列宽这类版式参数：L{8.4cm} / p{6.6cm} / m{2cm}（嵌套括号，单独处理）
    text = re.sub(r"[LpmbX]\\{\\s*[\\d.]+\\s*(?:cm|mm|pt|em)\\s*\\}", " ", text)
    text = _blank_multiline_args(text)
    for line in text.splitlines():
        s = _strip_noise(line)
        if not s:
            continue
        # 去掉 \ref{...} \cite{...} 里的内容
        s = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?\{[^{}]*\}", " ", s)
        # ── 分词前先做三项归一（第 110 轮，见下）──
        # 原来的 `-?\d+(?:\.\d+)?` 会把三类正常数字切碎，
        # 于是「切碎的碎片」被当成「没有出处的数字」，直接压低了溯源率：
        #   ① 科学计数法 3.3342e-12  →  "3.3342" 与 "-12"
        #   ② 年份区间   1970-1975   →  "1970" 与 "-1975"（负号被当减号）
        #   ③ 千分位     51,737      →  "51" 与 "737"
        # 这不是论文写错，是**度量本身**错 —— 正是本文要抓的那类缺陷。
        s = re.sub(r"(\d{4})\s*[-\u2013\u2014]\s*(\d{4})", r"\1 \2", s)
        s = re.sub(r"(?<=\d),(?=\d{3}\b)", "", s)
        # ④ LaTeX 千分位 10{,}233 / 10\,233 → 10233（第 112 轮）。
        #    不还原的话会被切成 "10" 与 "233" 两个无源数字。
        s = re.sub(r"(?<=\d)\{,\}(?=\d{3})", "", s)
        s = re.sub(r"(?<=\d)\\?,(?=\d{3}\b)", "", s)
        # ⑥ **标识符里的编号**：case-021 / fig-4 / tab-12 / eq-3 / sec-5
        #    不抹的话 `case-021` 被切成「-021」（当负数）与「021」两个无源 token。
        #    实测（第 383 轮，out/make_heat_sink）：6 个未溯源数全是这一类 ——
        #    「The reference archive contains 3 competition cases ... case-021 (2015) ...」
        #    参数 021/043/044 与年份 2015/2018 被当成测量值。
        #    这是**度量错误**，不是论文写错 —— 与本文第 110 轮那三类归一同一性质。
        s = re.sub(r"\b(?:case|Case|fig|Fig|tab|Tab|eq|Eq|sec|Sec|"
                   r"step|Step|item|Item|line|Line|board|Board)"
                   r"[-\u2010-\u2015_]?\d+(?![.\d])", " ", s)
        # ⑦ 括号里的单独年份：(2015) / （2018）—— 是文献/案例年份，不是测量值
        s = re.sub(r"[(（]\s*(?:19|20)\d{2}\s*[)）]", " ", s)
        # ⑤ 列宽这类版式参数：L{8.4cm} / p{6.6cm}（嵌套括号，单独处理）
        s = re.sub(r"[LpmbX]\{\s*[\d.]+\s*(?:cm|mm|pt|em)\s*\}", " ", s)
        for m in re.finditer(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", s):
            tok = m.group(0)
            try:
                v = float(tok)
            except ValueError:
                continue
            if skip_meta and v in PLAUSIBLE_META:
                continue
            out.append((tok, line.strip()[:80]))
    return out

def _decimals(x: float) -> int:
    """这个数写出了几位小数（用 repr，避开科学计数法）。"""
    r = repr(float(x))
    if "e" in r or "E" in r:
        # 1e-05 这类：按有效位数算
        mant = r.split("e")[0].split("E")[0]
        return len(mant.replace("-", "").replace(".", "").lstrip("0"))
    if "." not in r:
        return 0
    return len(r.split(".")[1])

def _written_decimals(tok: str) -> int | None:
    """按**论文里写出来的样子**数精度。这是全项目唯一的实现。

    第 122 轮（红队独立诊断 §3.5c）：交接文件说「单一分词器」已经统一了
    两套口径，其实只统一了 **token 集合**，没统一 **精度** ——
    `freeze.check_paper` 用 `freeze._decimals`，`verify.trace` 用
    `verify._written_decimals`。同一份产物于是出现
    「gate PASS 116/116、verify 报 88.0%」这种自相矛盾。
    现在 freeze._decimals 直接委托本函数，只剩这一处。

    科学计数法必须按**有效位数**换算，返回值可以是负数：
        "5.924e+04" → -1（最低位在十位）
        "1.96e-11"  → 13
    原来遇到 `e` 直接返回 None，调用方退回 `repr(float)` 的小数位
    （"15410.0" → 1 位），于是 15409.069 写的 1.541e+04 判不过。
    """
    t = str(tok).strip().replace("\u2212", "-").rstrip("%").replace(",", "")
    m = re.fullmatch(r"([+-]?)(\d+)(?:\.(\d+))?[eE]([+-]?\d+)", t)
    if m:
        intpart = m.group(2)
        frac = m.group(3) or ""
        exp = int(m.group(4))
        digits = len(intpart.lstrip("0") or "0") + len(frac)
        return digits - 1 - exp
    return len(t.split(".")[1]) if "." in t else 0

def _near(a: float, b: float, decimals: int | None = None) -> bool:
    """论文里的 a 能不能由输出里的 b 解释。

    一条判据：**a 必须是 b 按 a 的小数位舍入的结果**。

        round(b, decimals(a)) == a

    它同时挡住两种作弊，又放过真实舍入：

      真实舍入   a=0.00743(5位)  b=0.0074342   round(b,5)=0.00743   ✓
      编个高分   a=0.9999(4位)   b=1.0         round(1.0,4)=1.0     ✗
      改第 3 位  a=0.9999(4位)   b=0.9975      round(0.9975,4)≠a    ✗

    关键是 round 不会「补精度」：1.0 舍到 4 位还是 1.0，不会变成 0.9999。
    之前用「相对误差 0.5%」判，1.0 与 0.9999 只差 0.01%，就漏了。

    百分比换算（0.5918 与 59.18）先做 scale 再走同一条判据。
    """
    if a == b:
        return True
    da = _decimals(a) if decimals is None else decimals

    def _ok(x: float) -> bool:
        try:
            return abs(round(x, da) - a) <= 1e-12
        except (ValueError, OverflowError):
            return False

    if _ok(b):
        return True
    for scale in (100.0, 0.01):
        if _ok(b * scale):
            return True
    return False

def collect_output_numbers(outputs) -> list[float]:
    """从插件的结构化输出里收集所有数（递归 JSON）。"""
    nums = []

    def walk(o):
        if isinstance(o, bool):
            return
        if isinstance(o, (int, float)):
            nums.append(float(o))
        elif isinstance(o, str):
            for m in re.finditer(r"-?\d+(?:\.\d+)?", o):
                try:
                    nums.append(float(m.group(0)))
                except ValueError:
                    pass
        elif isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, (list, tuple)):
            for v in o:
                walk(v)

    walk(outputs)
    return nums

def trace(tex: str, outputs) -> dict:
    """主函数。返回 ok / untraced / traced_ratio。"""
    cand = extract_numbers(tex)
    pool = collect_output_numbers(outputs)
    untraced = []
    for tok, line in cand:
        try:
            v = float(tok)
        except ValueError:
            continue
        # 用 token 的书写精度，而不是 float 的 repr（见 _written_decimals）
        dec = _written_decimals(tok)
        if not any(_near(v, p, dec) for p in pool):
            untraced.append(dict(token=tok, line=line))
    total = len(cand)
    return dict(ok=not untraced,
                n_numbers=total,
                n_untraced=len(untraced),
                traced_ratio=(1 - len(untraced) / total) if total else 1.0,
                untraced=untraced)

def _looks_self_proved(obj) -> bool:
    """这份 JSON 是不是「拿论文自己的数当溯源表」？

    第 122 轮（红队独立诊断 §3.5d）：`freeze.check_paper` 有
    `_self_proving` 检查，`verify` 没有 —— 于是 A2 那条攻击
    （用论文里的数生成冻结表，再让论文去这张表里「溯源」）
    能绕过 verify 门。判据与 freeze 保持一致：条目全带 path 且
    path 全是 self/paper/tex（或空）时，视为自证。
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
    return all(p.strip().lower() in ("", "self", "paper", "tex")
               for p in paths)

def load_outputs(out_dir: str) -> list:
    """把插件落在 out/ 下的结构化产物读进来当溯源池。

    原来只读 .json —— 而插件的一等产物大量是 CSV
    （abilities.csv / layers.csv / topsis.csv / greedy_vs_opt.csv …），
    只读 JSON 会让「来源就在隔壁表里」的数被判成无出处。
    CSV 按文本行读（不解析列类型），数字仍由 collect_output_numbers 统一抽取。

    第 122 轮：自我冻结的 JSON 不进池（见 _looks_self_proved）。
    """
    pool = []
    for root, _dirs, files in os.walk(out_dir):
        for f in files:
            if f.startswith("."):
                continue
            p = os.path.join(root, f)
            if f.endswith(".json"):
                try:
                    obj = json.load(open(p, encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    continue
                if _looks_self_proved(obj):
                    continue
                pool.append(obj)
            elif f.endswith(".csv"):
                try:
                    pool.append(open(p, encoding="utf-8",
                                     errors="replace").read())
                except OSError:
                    continue
    return pool

def report(r: dict) -> str:
    L = [f"数字溯源：{r['n_numbers'] - r['n_untraced']}/{r['n_numbers']} "
         f"({r['traced_ratio'] * 100:.1f}%)"]
    if r["untraced"]:
        L.append(f"  ⚠ {r['n_untraced']} 个数字在插件输出里找不到来源：")
        for u in r["untraced"][:15]:
            L.append(f"    · {u['token']}  ← {u['line']}")
        if r["n_untraced"] > 15:
            L.append(f"    … 还有 {r['n_untraced'] - 15} 个")
        L.append("  这些数字必须删掉或改成插件算出来的值。")
    return "\n".join(L)
