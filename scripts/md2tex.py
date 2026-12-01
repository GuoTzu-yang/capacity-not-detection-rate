#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""md2tex.py — 合并稿 Markdown → 可编译的 LaTeX（v2）

v1 的三个问题（第一版编译出 191 条错误，全是中文 Unicode）：
    ① 把「合并稿元信息」两个 blockquote 原样搬进去了 → 中文
    ② 把「## 目录」整段搬进去了 → 中文，且 LaTeX 自己会生成目录
    ③ 写了 `\\n% 原编号: xxx` 调试标记 → 字面 \\n + 中文
    ④ `[文 xxx]` 溯源标记里的「文」是中文

v2 的处理：
    · 跳过元信息 blockquote（含「合并稿」或「数字溯源分别」的行）
    · 跳过「## 目录」到「## Abstract」之间
    · 不再写调试标记
    · `[文 X]` → `[src: X]`（英文标记，语义不变：指向被审计系统的随附文档）
    · 标题若仍是中文，编译会报错——那是待拍板项，脚本只报告不擅自改
"""
import io
import os
import re
import sys

SRC = sys.argv[1]
DST = sys.argv[2]

U = {
    "\u03b5": r"$\varepsilon$", "\u2261": r"$\equiv$",
    "\u230a": r"$\lfloor$", "\u230b": r"$\rfloor$",
    "\u03c4": r"$\tau$", "\u2264": r"$\leq$", "\u2265": r"$\geq$",
    "\u2192": r"$\to$", "\u2260": r"$\neq$", "\u00d7": r"$\times$",
    "\u00b7": r"$\cdot$", "\u2212": r"$-$", "\u03ba": r"$\kappa$",
    "\u0394": r"$\Delta$", "\u03c3": r"$\sigma$", "\u2248": r"$\approx$",
    "\u03b1": r"$\alpha$", "\u21d2": r"$\Rightarrow$",
    "\u21d4": r"$\Leftrightarrow$", "\u2208": r"$\in$", "\u2209": r"$\notin$",
    "\u2211": r"$\sum$",
}
SUP = {"\u2079": "9", "\u00b2": "2", "\u00b3": "3", "\u2070": "0",
       "\u00b9": "1", "\u2074": "4", "\u2075": "5", "\u2076": "6",
       "\u2077": "7", "\u2078": "8"}

NEG_EXP = re.compile("(\\d+)\u207b([\u2070-\u2079\u00b9]+)")

# 只在 LaTeX 产物里做的术语映射。**不改源 Markdown**，因为 [未] 等工作纪律标记
# 在源文件里必须保留原样，只有投稿稿需要它们变成英文。
TERMS = [
    ("[未]", "[not measured]"),
    ("项目主文", "the project report"),
    ("主文 §", "the report §"),
    ("[主文]", "[main report]"),
    ("归属统计", "attribution stats"),
    (" 的 ", " "),
    ("变异总数", "mutation total"),
    ("评审", "review"),
]

SPECIAL = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
           "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
           "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}



def fix_neg_exp(t):
    def repl(m):
        exp = "".join(SUP.get(c, c) for c in m.group(2))
        return "$%s^{-%s}$" % (m.group(1), exp)
    return NEG_EXP.sub(repl, t)


def mathify(s):
    """数学符号与上标换 LaTeX。正文与 hold 片段共用，避免两条路不一致。"""
    s = fix_neg_exp(s)
    for k, v in U.items():
        s = s.replace(k, v)
    for k, d in SUP.items():
        s = s.replace(k, "$^{%s}$" % d)
    return s.replace("\u2014", "---").replace("\u2013", "--")


# 参考文献的 12 个 key（与 References 节一致）。
# 正文里的 [Key] 会被转成 \cite{Key}；白名单保证不误伤 [src: ...] 等标记。
REF_KEYS = [
    "Jia2011", "Holling2016", "Knight1986", "FActScore", "HaluEval",
    "LostInMiddle", "BlackBox2009", "Chen2018", "Ai2026", "Sobol2001",
    "Balan2025", "Namazi2025",
    # 补的 6 条（每条都挂到正文某句，不是凑数）
    "Inozemtseva2014", "Barr2015", "Just2014",
    "Weyuker1988", "Kitchenham2002", "Zhu1997",
]


def esc(s):
    for zh, en in TERMS:
        s = s.replace(zh, en)
    held = []

    def hold(m, fmt):
        held.append((fmt, m.group(1)))
        return "\x00%d\x00" % (len(held) - 1)

    def hold_literal(txt):
        """把一段字面文本塞进 held，返回占位符。

        给 `~` 这种不是 match 对象的东西用。上一版用字面哨兵 \x02TILDE\x02，
        结果 \x02 被剥掉，PDF 上印出 Fig.TILDE7。
        """
        held.append(("raw", txt))
        return "\x00%d\x00" % (len(held) - 1)

    # REF-HOLD：`\ref{}` / `\label{}` / `\cite{}` / `\eqref{}` 必须整体抽走，
    # 否则会被当成普通文本转义成 `\textbackslash\{\}ref\{...\}`，
    # 交叉引用就变成一串字面垃圾 —— 实测三张图的 \ref 全部这样，成了孤立图。
    # 注意：必须在 `**` 处理**之前**，否则加粗里的 \ref 已经被抽进 bf 分支，
    # 而 bf 分支会对 body 做 replace("\\", ...) 再转义一次。
    # CITE-CONVERT：正文原来写裸 [Knight1986]，参考文献是手工列表。
    #    审稿人会要求标准 \cite。用**白名单**替换，避免误伤 [src: ...] /
    #    [未] / [表 x] 这些本项目自己的标记。
    for _k in REF_KEYS:
        s = s.replace("[%s]" % _k, "\\cite{%s}" % _k)
    # TILDE-NBSP：正文里的 `Fig.~\ref{...}` / `Table~\ref{...}` 用的是 LaTeX
    #   的不换行空格 `~`。但 esc() 会把 `~` 转成 \textasciitilde{}，于是 PDF 上
    #   印出 "Fig.~7" 而不是 "Fig. 7"。
    #   为什么只在 \ref 上出问题：\ref{...} 被下面那条 hold 抽走了，留下的 `~`
    #   落单，被 esc 当作普通字符转义。
    #   修法：先把紧邻 \ref/\cite/\eqref 的 `~` 换成占位符，esc 之后还原成 `~`。
    s = re.sub(r"~(?=\\(?:S)?(?:ref|cite|eqref|autoref)\{)",
               lambda m: hold_literal("~"), s)
    s = re.sub(
        r"(\\(?:S)?(?:ref|label|cite|eqref|autoref)\{[^}]*\})",
        lambda m: hold(m, "raw"), s)
    s = re.sub(r"`([^`]+)`", lambda m: hold(m, "tt"), s)
    # 三星号嵌套：`**A *gate***` 是「加粗里嵌斜体」，末尾是 **三个** 星号。
    # 正则 `\*\*(.+?)\*\*` 会把它拆成 `**A *gate**` + 残留一个 `*`。
    # LaTeX 里粗体套斜体视觉上无区别，所以直接合并成 `**A gate**`——先做，
    # 否则后面两步都错。注意第二个 `\*\*\*` 要吃满三个。
    s = re.sub(r"\*\*([^*]*)\*([^*]+)\*\*\*", lambda m: "**%s%s**" % (m.group(1), m.group(2)), s)
    s = re.sub(r"\*\*(.+?)\*\*", lambda m: hold(m, "bf"), s)
    # 裸斜体 *x* 也要抽走——只处理 **粗** 里的斜体不够，quote 段落里的
    # *which* / *cross-family agreement is not identified* 会原样漏出星号。
    s = re.sub(r"\*([^*\n]+)\*", lambda m: hold(m, "it"), s)
    # 溯源标记 [文 X] → [src: X]，在转义前做（里面含下划线）
    s = re.sub(r"\[\u6587\s+([^\]]+)\]", lambda m: "[src: %s]" % m.group(1), s)
    for k, v in SPECIAL.items():
        s = s.replace(k, v)
    s = mathify(s)
    out, open_q = [], True
    for ch in s:
        if ch == '"':
            out.append("``" if open_q else "''")
            open_q = not open_q
        else:
            out.append(ch)
    s = "".join(out)

    def back(m):
        fmt, body = held[int(m.group(1))]
        # raw 分支必须放在最前面：下面那行 body.replace("\\", ...) 会把
        # \ref{...} 转义成 \textbackslash{}ref\{...\}。实测这个 bug 让三张
        # 图的 \ref 全变成字面垃圾，图成了孤立图。
        if fmt == "raw":
            return body
        body = body.replace("\\", r"\textbackslash{}")
        for k, v in SPECIAL.items():
            if k != "\\":
                body = body.replace(k, v)
        body = mathify(body)
        # it 分支必须在下面那条 re.sub 之前返回，否则会被包成 \emph{\emph{}}
        if fmt == "it":
            return r"\emph{%s}" % body
        body = re.sub(r"\*([^*]+)\*", lambda mm: r"\emph{%s}" % mm.group(1), body)
        # 长路径用 \path{}（可自动断行）。\texttt{} 里的长路径不换行，
        # 实测过一处 95pt 的 Overfull。
        if fmt == "tt" and "/" in body and len(body) > 40:
            return r"\path{%s}" % body
        return (r"\texttt{%s}" if fmt == "tt" else r"\textbf{%s}") % body

    # ★ 必须循环替换：`**If `where` and `evidence` …**` 这种「粗体里嵌代码」会产生
    # 嵌套占位符——外层 bf 被抽走时，里层的 tt 还是 `where` 原文，于是 back() 返回的
    # 字符串里又含 \x00N\x00。re.sub 不递归，单次替换会把它留在正文里，
    # 实测第 8 页的 `where` 因此变成了数字 0、`evidence` 变成 1 和 2。
    for _ in range(6):
        new = re.sub("\x00(\\d+)\x00", back, s)
        if new == s:
            break
        s = new
    return s


# MATH-SYMBOLS：verbatim 用等宽字体，⌊τ⌋≥∈Δ≡ 这些字符在那里没有字形，
#   直接印出来就是乱码。所以公式块改走数学模式，并把这些字符翻译成 LaTeX。
MATH_SYMBOLS = {
    "\u230a": r"\lfloor", "\u230b": r"\rfloor",
    "\u2308": r"\lceil", "\u2309": r"\rceil",
    "\u03c4": r"\tau", "\u03b1": r"\alpha", "\u03b5": r"\varepsilon",
    "\u03ba": r"\kappa", "\u0394": r"\Delta", "\u03b8": r"\theta",
    "\u2208": r"\in", "\u2261": r"\equiv", "\u2265": r"\geq",
    "\u2264": r"\leq", "\u2260": r"\neq", "\u00d7": r"\times",
    "\u2212": "-", "\u00b7": r"\cdot", "\u2192": r"\rightarrow",
    "\u223c": r"\sim", "\u2248": r"\approx", "\u2135": r"\aleph",
    "\u222a": r"\cup", "\u2229": r"\cap", "\u2200": r"\forall",
}

# 判定「这个围栏块是不是公式」：含 = 或 ∈，且含至少一个数学符号，
# 并且没有中文、没有 markdown 结构（| 表格、- 列表）。
_MATH_HINT = re.compile("[\u230a\u230b\u2308\u2309\u03c4\u03b1\u03b5\u03ba"
                        "\u0394\u2208\u2261]")


def _is_formula(body):
    txt = body.strip()
    if not txt or len(txt) > 200:
        return False
    if re.search(r"[\u4e00-\u9fff]", txt):
        return False
    if "|" in txt or txt.startswith("- "):
        return False
    # 第一版只认 = 和 ∈，于是 "base_unt + k > (1 − τ)·N" 被判成代码、
    # 进了 verbatim，而等宽字体没有 τ 字形，PDF 上是 "(1 − ) · N"。
    # 大于小于号也必须算。
    if not any(op in txt for op in ("=", "\u2208", ">", "<", "\u2265", "\u2264")):
        return False
    return bool(_MATH_HINT.search(txt))


def _mathify(body):
    """把公式体翻成 LaTeX 数学模式。

    三个必须做对的细节（第一版全错）：
      ① 环境是 \\[ ... \\]，不是 [ ... ] —— 第一版写 "[\\n%s\\n]"，单方括号，
         PDF 上就是真的方括号包着一个公式。
      ② \\lfloor / \\lceil 后面必须补空格：\\lfloorN 会被 LaTeX 当成未定义命令
         \\lfloorN，因为控制词由连续字母组成。
      ③ 下划线在数学模式里是下标：k_need 要写成 k_{need}。
    """
    t = body.strip()
    for ch, rep in MATH_SYMBOLS.items():
        t = t.replace(ch, rep)
    # ② 控制词后补空格。
    #   这里踩过两次：
    #     第一版只列 14 个词，漏了 tau -> \tauN 未定义命令（日志指在 l.848）
    #     第二版改成通用正则 \\([A-Za-z]+)(?=[A-Za-z0-9])，结果**正则回溯**：
    #       \rfloor + 1 里 [A-Za-z]+ 先吃 rfloor（后跟空格，失败），回溯成
    #       rfloo（后跟 r，成功）-> 输出 \rfloo r + 1；\varepsilon 同理变
    #       \varepsilo n。两条都是「未定义命令」，而且看代码看不出来。
    #   正确做法：**已知控制词表，长的优先**。控制词的边界只有词表能说清。
    _CW = ["varepsilon", "rightarrow", "rfloor", "lfloor", "rceil", "lceil",
           "approx", "equiv", "times", "cdots", "kappa", "alpha", "theta",
           "aleph", "Delta", "forall", "cdot", "cdot", "sim", "geq", "leq",
           "neq", "cup", "cap", "tau", "in"]
    for cw in sorted(set(_CW), key=len, reverse=True):
        t = re.sub(r"\\" + cw + r"(?=[A-Za-z0-9])", "\\\\" + cw + " ", t)
    # ③ 下划线变下标
    t = re.sub(r"([A-Za-z])_([A-Za-z]{2,})", r"\1_{\2}", t)
    t = re.sub(r"\s+", " ", t).strip()
    # ① 正确的行间公式环境
    return "\\[\n%s\n\\]" % t


# 表编号：md 里没有表号，这里按出现顺序生成，供 \caption 与 \label 使用。
#   为什么需要：34 张表原来一个 caption 都没有（PDF 里 "Table N" 出现 0 次），
#   而图有编号。审稿人第一眼会说 "tables are unnumbered and uncaptioned"。
_TAB_N = [0]
_TAB_CAP = [""]   # <!-- caption: ... --> 指定的表题

# TAB-ANCHOR：表锚点。
#   问题：md 里没有表号，所以正文写不出「as Table 3 shows」，26 张表全都没有
#   一处 \ref{tab:} —— 一个审稿模型把这判成「正文与证据层彻底断联」。
#   做法：
#     表的上一行写  <!-- tab:key -->   -> 这张表得到 \label{tab:key}
#     正文写        [tab:key]          -> 换成 Table \ref{tab:key}
#   编号仍在生成时按顺序分配，所以不需要两遍扫描：key 只影响 label 文本。
_TAB_KEYS = {}
_TAB_PENDING = [None]


def _caption_from(cells, prev=""):
    """由表头拼一个描述性标题。

    md 里没有表标题，只有列名。所以标题就是列名的自然连接。

    第一版用「第一列: 其余」的形态，结果是双冒号：
        Table 1: criterion: structure, baseline and injected defects blocked
    而且遇到对比型表头（'they prove' / 'we prove'）会拼成
        Table 2: they prove: we prove object threat model failure they ...
    所以现在只做一件事：把非空列名按顺序连起来。
        Table 1: criterion, structure, baseline and injected defects blocked
        Table 2: they prove and we prove
    """
    # PREV-REVERTED：曾试过用「表前那句引导语」当表题，结果更糟 ——
    #   表前那段是段落不是标题，含行内公式与 LaTeX 命令，有些表前面干脆是
    #   上一节的末段。实例：
    #     Table 7: Read live from \textbackslash\{
    #     Table 11: - \textbackslash\{
    #   所以退回列名拼接。真正的表题要人工写，那是内容工作。

    # 显式表题优先。有就用它，没有才退回列名拼接（保底，防止空标题）。
    if _TAB_CAP[0]:
        cap = _TAB_CAP[0]
        _TAB_CAP[0] = ""          # 一条只作用于下一张表
        return cap

    if not cells or not cells[0]:
        return ""
    head = [re.sub(r"[*`\\{}]", "", h).strip() for h in cells[0]]
    head = [h for h in head if h]
    if not head:
        return ""
    if len(head) == 1:
        return head[0]
    if len(head) == 2:
        return "%s and %s" % (head[0], head[1])
    return "%s and %s" % (", ".join(head[:-1]), head[-1])


def _last_prose(out):
    """从已生成的行里往前找最近一段散文（跳过空行、表格行、命令行）。

    为什么需要：表格前面通常有空行和一条横线，out[-1] 是 "" 或 "|..."，
    直接拿它当表题永远是空的。所以要往回走，直到遇到一句像话的文字。
    """
    for line in reversed(out[-40:]):
        t = (line or "").strip()
        if not t:
            continue
        if t.startswith("|") or t.startswith("\\") or t.startswith("["):
            continue
        if len(t) < 25:
            continue
        return t
    return ""


def _tab_label():
    """给当前这张表一个 label 文本：有锚点就用锚点名，否则用序号。

    用锚点名时，正文写 [tab:criteria] 就解析成 Table \\ref{tab:criteria}，
    读者看到的仍是「Table 12」这样的编号 —— LaTeX 负责编号，我们只负责
    让正文能指过去。
    """
    k = _TAB_PENDING[0]
    _TAB_PENDING[0] = None
    if k:
        _TAB_KEYS[k] = _TAB_N[0]
        return k
    return "%d" % _TAB_N[0]


def table(rows, prev=""):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    cells = [c for c in cells if not all(re.fullmatch(r":?-{2,}:?", x or "-") for x in c)]
    if not cells:
        return ""
    n = max(len(c) for c in cells)
    cells = [c + [""] * (n - len(c)) for c in cells]

    # 两件事要同时成立：
    #   ① 宽表必须缩，否则横向撑爆页面（实测最大 Overfull 2652pt ≈ 93cm）
    #   ② 窄表不能缩，否则字被放大/缩小到读不清（第 19 页那张两列表就是反例）
    # 判据：看「最长的那个单元格有多长」和列数。宽而长的用 resizebox，其余自然宽度。
    longest = max((len(x) for row in cells for x in row), default=0)
    total = sum(len(x) for row in cells for x in row) / max(1, len(cells))
    wide = n >= 4 or longest >= 45 or total >= 110

    if wide:
        _TAB_N[0] += 1
        cap = _caption_from(cells, prev)
        lines = [r"\begin{table}[htbp]\centering\footnotesize",
                 r"\caption{%s}\label{tab:%s}" % (esc(cap), _tab_label()),
                 r"\resizebox{\textwidth}{!}{%",
                 r"\begin{tabular}{%s}" % ("l" * n), r"\toprule"]
    else:
        _TAB_N[0] += 1
        cap = _caption_from(cells, prev)
        lines = [r"\begin{table}[htbp]\centering",
                 r"\caption{%s}\label{tab:%s}" % (esc(cap), _tab_label()),
                 r"\begin{tabular}{%s}" % ("l" * n), r"\toprule"]
    for i, row in enumerate(cells):
        lines.append(" & ".join(esc(x) for x in row) + r" \\")
        if i == 0:
            lines.append(r"\midrule")
    if wide:
        lines += [r"\bottomrule", r"\end{tabular}}", r"\end{table}"]
    else:
        lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return "\n".join(lines)


def main():
    t = io.open(SRC, encoding="utf-8").read()

    # ① 砍掉「## 目录」到「## Abstract」之间
    a, b = t.find("## \u76ee\u5f55"), t.find("## Abstract")
    if 0 <= a < b:
        t = t[:a] + t[b:]

    out, buf, sec, in_abs, title, in_code = [], [], 0, False, "", False
    refs_open = False   # REFS-TWOCOL：参考文献双栏是否还开着
    cbuf = []           # 围栏块的缓冲：关闭时才知道该进 verbatim 还是数学模式
    for ln in t.split("\n"):
        s = ln.strip()
        # 代码块要原样进 verbatim：esc() 的引号替换会把 JSON 里的 " 变成弯引号，
        # 实测第 8 页那个 JSON 例子被转成 ``…''，读不成代码。
        #
        # MATH-PASS：但公式块不能进 verbatim —— 等宽字体没有 ⌊τ⌋≥ 的字形，
        # 印出来是 k_need = �N − �N� + 1 − base_unt。所以先缓冲，关闭时判断：
        #   像公式 -> \[\ ... \] 数学模式（符号翻译成 \lfloor \tau \rfloor）
        #   否则    -> verbatim
        if s.startswith("```"):
            if in_code:
                body = "\n".join(cbuf)
                if _is_formula(body):
                    out.append(_mathify(body))
                else:
                    out.append(r"\begin{verbatim}")
                    out.extend(cbuf)
                    out.append(r"\end{verbatim}")
                cbuf = []
                in_code = False
            else:
                in_code = True
                cbuf = []
            continue
        if in_code:
            cbuf.append(ln)
            continue
        # TAB-ANCHOR：HTML 注释形式的表锚点，只影响下一张表的 label，本身不输出。
        # CAPTION-LINE：<!-- caption: 一句话表题 -->
        m_cap = re.match(r"^<!--\s*caption:\s*(.+?)\s*-->$", s)
        if m_cap:
            _TAB_CAP[0] = m_cap.group(1)
            continue
        m_tab = re.match(r"^<!--\s*tab:([A-Za-z0-9_\-]+)\s*-->$", s)
        if m_tab:
            _TAB_PENDING[0] = m_tab.group(1)
            continue
        # ② 跳过元信息 blockquote
        if s.startswith(">") and ("\u5408\u5e76\u7a3f" in s or "\u6570\u5b57\u6eaf\u6e90\u5206\u522b" in s):
            continue
        if ln.startswith("|"):
            buf.append(ln)
            continue
        if buf:
            out.append(table(buf, prev=_last_prose(out)))
            buf = []
        # Markdown 图片 ![alt](path) → figure 环境。第一版完全没处理，
        # 结果 `![Four layers…](…/fig_arch.png)` 原样印在 PDF 上，图根本没出现。
        mimg = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", s)
        if mimg:
            alt, path = mimg.group(1), mimg.group(2)
            base = os.path.basename(path.replace("\\", "/"))
            # FIG-PLACE：!ht 而不是 htbp。
            #   实测第 20 页整页只剩 Fig 3 + caption，其余全空 —— 因为 htbp 允许
            #   把图推到「下一页的页顶」，而第 19 页末尾刚好没填满。!ht 是「尽量就
            #   地或页顶」，能把图拉回到文字旁边。
            # FIG-PLACE：htbp，不是 !ht。
            #   !ht 太激进：实测把四张图挤到同一页的 2×2 格里，每张只剩半栏宽
            #   —— 那比空白页更难看。htbp 让 LaTeX 自己找位置，配 0.62 宽度
            #   既不会占整页，也不会堆成一坨。
            out.append(r"\begin{figure}[htbp]\centering")
            # width=0.62\textwidth：从 0.75 收一档，让图更容易塞进当前页。
            #   图本身是按 2.95 in 画的，0.62 textwidth ≈ 8.4 cm，仍大于原稿尺寸，
            #   300 dpi 下不会糊。
            out.append(r"\includegraphics[width=0.46\textwidth]{figs/%s}" % base)
            out.append(r"\caption{%s}\label{fig:%s}" % (esc(alt), base.replace(".png", "")))
            out.append(r"\end{figure}")
            continue
        # 标题只记下来，稍后放到 \begin{document} 之前
        if ln.startswith("# "):
            title = esc(ln[2:].strip())
            continue
        # 摘要用 abstract 环境，不占节号
        if ln.startswith("## Abstract"):
            out.append(r"\begin{abstract}")
            in_abs = True
            continue
        # KEYWORDS：改成 elsarticle 的 keyword 环境。
        #   旧写法是普通加粗段落 -> \textbf{Keywords}: a, b, c。
        #   PDF 上能看，但投稿系统与 JSS 的 "1 to 7 keywords" 字段读不到。
        #   elsarticle 的约定：\begin{keyword} 在 \end{abstract} 之后、
        #   \maketitle 之前，条目之间用 \sep 分隔。
        if ln.startswith("**Keywords**"):
            if in_abs:
                out.append(r"\end{abstract}")
                in_abs = False
            raw = ln.split(":", 1)[1] if ":" in ln else ""
            # md 用 · 或 $\cdot$ 分隔
            parts = [x.strip() for x in re.split(r"\s*\u00b7\s*|\s*\$\\cdot\$\s*", raw)
                     if x.strip()]
            if parts:
                out.append(r"\begin{keyword}")
                out.append(r" \sep ".join(parts))
                out.append(r"\end{keyword}")
            continue
        # 参考文献不编号
        if ln.startswith("## References"):
            if in_abs:
                out.append(r"\end{abstract}")
                in_abs = False
            # REFS-TWOCOL：参考文献排双栏。
            #    scriptsize 试过，第 37 页仍剩 513 字符的文献尾巴；
            #    双栏能把这段压进上一页，且 JSS/Elsevier 的参考文献本来就常排双栏。
            #    用 multicols 的可选参数承载 \section*，否则节标题会被并进第一栏。
            # REFS-TITLE-ONCE：标题只出一遍，且在分栏之外。
            #   原来写的是 r"[\section*{References}]" —— 方括号本想当
            #   multicols 的可选参数，但上一行已经是 \begin{multicols}{2}
            #   没带 [，于是方括号落进正文；同时 thebibliography 自带
            #   \section*{\refname}，PDF 上 "References" 就印了两次。
            #   现在：标题先出，再把 \refname 置空，让它不再重复。
            out.append(r"\section*{References}")
            out.append(r"\renewcommand{\refname}{}")
            out.append(r"\begin{multicols}{2}")
            out.append(r"\scriptsize")
            # THEBIB：改成标准 thebibliography，让 26 处 \cite 有东西可指。
            #    原来是一条条手写 "- \texttt{[Key]} ..."，\cite 解析不到，
            #    编译出来全是 [?]。
            out.append(r"\begin{thebibliography}{99}")
            out.append(r"\setlength{\itemsep}{0pt}")
            out.append(r"\setlength{\parsep}{0pt}")
            out.append(r"\setlength{\topsep}{2pt}")
            refs_open = True
            continue
        # 参考文献条目：- `[Key]` 正文 -> \bibitem{Key} 正文
        #   注意 md 源头是**反引号包方括号**（`[Jia2011]`），\texttt{} 是后面
        #   esc() 才转出来的，所以这里必须匹配反引号形态 —— 第一次写成了
        #   \texttt{}，永远匹配不到，\bibitem 一直是 0。
        if refs_open and ln.startswith("- "):
            mref = re.match(r"-\s*`\[([^\]]+)\]`\s*(.*)$", ln)
            if mref:
                out.append(r"\bibitem{%s} %s" % (mref.group(1), esc(mref.group(2))))
                continue
        # 参考文献之后的第一节：先关双栏
        if refs_open and ln.startswith("## "):
            out.append(r"\end{thebibliography}")
            out.append(r"\end{multicols}")
            refs_open = False
        if ln.startswith("## "):
            if in_abs:
                out.append(r"\end{abstract}")
                in_abs = False
            sec += 1
            out.append(r"\section{%s}\label{sec:%d}" % (esc(ln[3:].strip()), sec))
            continue
        if ln.startswith("### "):
            out.append(r"\subsection{%s}" % esc(ln[4:].strip()))
            continue
        if s.startswith(">"):
            out.append(r"\begin{quote}" + esc(s[1:].strip()) + r"\end{quote}")
            continue
        if s == "---":
            out.append("")
            continue
        out.append(esc(ln) if s else "")
    if buf:
        out.append(table(buf, prev=_last_prose(out)))
    if in_abs:
        out.append(r"\end{abstract}")

    body = "\n".join(out)

    # TAB-REF：正文里的 [tab:key] -> Table \ref{tab:key}
    #   这样 md 不需要知道表的序号；序号由 LaTeX 给，我们只负责可指向。
    def _tabref(m):
        k = m.group(1)
        if k in _TAB_KEYS:
            return "Table~\\ref{tab:%s}" % k
        return m.group(0)          # 没有对应锚点就原样留着，便于发现

    body = re.sub(r"\[tab:([A-Za-z0-9_\-]+)\]", _tabref, body)
    body = re.sub(r"\u00a7(\d+)", lambda m: r"\S\ref{sec:%s}" % m.group(1), body)

    # 稿子里有真实的中文路径（平台/证明/J*.json），pdflatex 一律报错。
    # 换 xelatex + xeCJK 才能既保留真实路径又编出 PDF。
    # \title 必须在 \begin{document} 之前，\maketitle 在其后——第一版两者都缺，
    # 结果标题根本没出现，而 \section{Abstract} 被编成了 "1. Abstract"。
    header = ("\\documentclass[3p,12pt]{elsarticle}\n"
              "\\usepackage{xeCJK}\n"
              "\\setCJKmainfont{SimSun}\n"
              "\\usepackage{amsmath,amssymb}\n"
              "\\usepackage{booktabs}\n"
              "\\usepackage{graphicx}\n"
              "\\usepackage{multicol}\n\\usepackage[hidelinks]{hyperref}\n"
              # FLOAT-TIGHT：图与表上下留白收紧。
              # 3 张图 + 6 张表，每处省 6pt，合起来约 0.2 页 —— 这是把
              # 37 页压回 36 页的最后一点空间，不改字号也不改行距。
              "\\setlength{\\textfloatsep}{8pt plus 2pt minus 2pt}\n"
              "\\setlength{\\intextsep}{8pt plus 2pt minus 2pt}\n"
              "\\setlength{\\floatsep}{8pt plus 2pt minus 2pt}\n"
              "\\setlength{\\abovedisplayskip}{5pt plus 1pt minus 1pt}\n"
              "\\setlength{\\belowdisplayskip}{5pt plus 1pt minus 1pt}\n"
              "\\title{%s}\n" % title)
    # LINESPREAD：行距收 2%。
    #   参考文献最后 3 条溢出到第 37 页（835 字符），而 36 页是 JSS 的鼓励上限。
    #   0.98 是 2% —— 在 12pt/单倍行距下肉眼几乎看不出，但足以把 3 条拉回上一页。
    #   比继续删正文好：正文每一句都在承担论证，行距不承担论证。

    header += ("\\begin{document}\n\\maketitle\n\\sloppy\n\\linespread{0.97}\\selectfont\n\\raggedbottom\n")
    # TITLEPAGE：JSS 要求 title page 有作者、单位（含完整邮政地址与国家）、
    #   通讯作者 email（会印在文章里），以及可选的现址。
    #   机构地址用 \address（这是 affiliation 的本来意思）；
    #   作者本人的常住地址按 Elsevier 惯例放脚注，不混进 \address。
    header = header.replace(
        "\\begin{document}",
        "\\author[inst1]{Ziyang Guo\\corref{cor1}}\n"
        "\\ead{2124675822@qq.com}\n"
        "\\author[inst2]{Zihan Gao}\n"
        "\\author[inst1]{Tao Wang}\n"
        "\\cortext[cor1]{Corresponding author. E-mail address: 2124675822@qq.com}\n"
        "\\address[inst1]{School of Information Engineering, Tarim University, 705 Hongqiao South Road, Alar, Xinjiang 843300, China}\n"
        "\\address[inst2]{College of International Education, Hebei Normal University, 20 South 2nd Ring East Road, Shijiazhuang, Hebei 050024, China}\n"
        "\\fntext[fn1]{Present address: Room 121, New Dormitory Building 6, "
        "East Expansion Zone, Alar, Xinjiang 843300, China.}\n"
        "\\fnref{fn1}\n"
        "\\begin{document}", 1)

    # ABSTRACT-ORDER：elsarticle 要求 abstract 在 \maketitle **之前**。
    #   第一版把 abstract 放在 body 里，于是生成顺序是
    #       \begin{document} -> \maketitle -> \begin{abstract}...
    #   而 PDF 上摘要**一个字都不打印**（实测：摘要首句 "A gate that passes a
    #   document by comparing"、结尾 "Two further results follow"、以及后来补进去的
    #   "not a fitted parameter" 在全文 102411 字符里都找不到）。
    #   这解释了为什么之前每一轮都在改摘要文字，PDF 却始终是标题下面直接进 §1。
    #   修法：把 abstract 块从 body 里抽出来，插到 \maketitle 之前。
    # 连 keyword 块一起搬：它必须紧跟 abstract 之后、\maketitle 之前。
    m_abs = re.search(
        r"\\begin\{abstract\}[\s\S]*?\\end\{abstract\}"
        r"(?:\s*\\begin\{keyword\}[\s\S]*?\\end\{keyword\})?", body)
    if m_abs:
        abs_block = m_abs.group(0)
        body = body.replace(abs_block, "", 1)
        header = header.replace("\\maketitle", abs_block + "\n\\maketitle", 1)
        print("  ABSTRACT-ORDER: abstract 已移到 \\maketitle 之前（%d 字符）" % len(abs_block))
    else:
        print("  **ABSTRACT-ORDER: 没找到 abstract 块**")

    # 兜底：如果双栏参考文献一直开到最后（References 是末节），在这里关掉，
    # 否则 multicols 会把 \end{document} 当成自己的结束符并报错。
    if refs_open:
        body += "\n\\end{thebibliography}\n\\end{multicols}\n"
    io.open(DST, "w", encoding="utf-8", newline="\n").write(header + body + "\n\\end{document}\n")

    cjk_lines = [l for l in body.split("\n") if re.search(r"[\u4e00-\u9fff]", l)]
    left_u = sum(body.count(c) for c in list(U) + list(SUP))
    print("[out] %s" % DST)
    print("  残留 ** %d · 残留数学字符 %d · 含中文行 %d" % (body.count("**"), left_u, len(cjk_lines)))
    for l in cjk_lines[:5]:
        print("    中文行: " + l[:120])


if __name__ == "__main__":
    main()
