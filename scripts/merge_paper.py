"""把 9 份分节文件合成一篇连续的稿。

做的事：
  1. 按节序读取 9 份文件
  2. 去掉各自的「文件头」（第 1 个 H1 与其后的引用块）
  3. 去掉各分节末尾的「数字溯源表」（合并稿里单独汇总）
  4. 拼成一整篇，前置总目录 + 摘要
  5. 输出统计

不做的事：不改任何正文内容。
"""
from _paths import root as _root, ev as _ev, paper_dir as _paper_dir, dir_of as _dir_of
import io
import os
import re

ARCH = _root()
D = _dir_of('paper_src')

ORDER = [
    ("00-合并稿-摘要与引言.md", "摘要 + §1 引言"),
    ("00b-相关工作.md", "§2 相关工作"),
    ("01-架构.md", "§3 架构"),
    ("02-证据强度.md", "§4 证据强度"),
    ("03-出处三级.md", "§5 出处三级"),
    ("04-跨族盲标-两代kappa.md", "§6 跨族盲标"),
    ("05-新增三节.md", "§7–§9"),
    ("06-失效与边界.md", "§10–§11"),
    ("07-讨论与结论.md", "§12–§13 + 参考文献"),
]

TITLE = "Capacity, Not Detection Rate: What an Aggregate Audit Gate Actually Measures"


def strip_head(text):
    """去掉分节文件的 H1 与其后的引用块（> 开头），保留正文。"""
    lines = text.split("\n")
    out, i = [], 0
    # 跳过开头的 H1
    while i < len(lines) and not lines[i].startswith("# "):
        i += 1
    i += 1
    # 跳过紧随其后的空行与引用块
    while i < len(lines):
        s = lines[i].strip()
        if s == "" or s.startswith(">"):
            i += 1
            continue
        break
    # 跳过可能的分隔线
    while i < len(lines) and lines[i].strip() in ("", "---"):
        i += 1
    return "\n".join(lines[i:])


def strip_prov(text):
    """去掉末尾的「数字溯源表」小节。"""
    idx = text.find("## 数字溯源表")
    if idx < 0:
        return text
    return text[:idx].rstrip() + "\n"


def main():
    parts = []
    stats = []
    for fn, label in ORDER:
        p = os.path.join(D, fn)
        raw = io.open(p, encoding="utf-8").read()
        body = strip_prov(strip_head(raw))
        parts.append(body)
        stats.append((label, fn, len(body)))
        print("%-18s %-30s %6d 字符" % (label, fn, len(body)))

    # 这里的条数原来写死成 138，后来 125 / 179 / 190 都出现过 —— 每次加断言就过时一次，
    # 而核永远是绿的（它看不见「核自己有多少条」）。改成从 claim_audit.py 现数：
    # CHECKS 列表里每条是 4 元组 (label, want, getter, tol)，所以数行首的 "(" 不可靠，
    # 直接数 `lambda:` 出现次数 —— 每条断言恰好一个 getter lambda。
    try:
        _ca = io.open(os.path.join(D, "claim_audit.py"), encoding="utf-8").read()
        n_assert = _ca.count("lambda:")
        n_note = "（现 %d 条）" % n_assert if n_assert else ""
    except Exception as _e:
        # 数不出来就不写数字，别写错数字
        n_note = ""
    toc = ["# " + TITLE, "",
           "> **合并稿** · 2026-11-30 · 由 9 份分节文件按节序合成，正文未经改写。",
           "> 数字溯源分别在各分节文件末尾；合并稿的数字核对由 `05-文档/论文/claim_audit.py`%s承担。" % n_note,
           "", "## 目录", ""]
    toc += ["%d. %s" % (i + 1, lab) for i, (lab, _, _) in enumerate(stats)]
    toc.append("")

    whole = "\n".join(toc) + "\n\n---\n\n" + "\n\n---\n\n".join(parts)
    out = os.path.join(D, "合并稿-全文.md")
    io.open(out, "w", encoding="utf-8", newline="\n").write(whole)

    print()
    print("合计 %d 字符 · %d 行" % (len(whole), whole.count("\n") + 1))
    print("[out] " + out)

    # 章节完整性检查
    hs = re.findall(r"^## (.+)$", whole, re.M)
    print()
    print("=== 全文的二级标题（%d 个）===" % len(hs))
    for h in hs:
        print("  " + h)


if __name__ == "__main__":
    main()
