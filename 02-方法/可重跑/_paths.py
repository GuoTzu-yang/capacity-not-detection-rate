#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_paths.py — 让同一套脚本在开发树和发布树里都能跑。

问题（这是一个真问题，不是洁癖）：
    37 个脚本原来都写死 `ARCH = r"C:\\Users\\21246\\Desktop\\model1-audit-archive"`。
    在开发者机器上它能跑；**换一台机器就失败**。而 README 承诺的是
    「clone 下来 python scripts/final_check.py 就能跑」。

    我第一次在发布树里试跑时它全部通过 —— 因为那些脚本悄悄读了本地开发树。
    那不是可复现，那是巧合。这个模块把那个巧合拿掉。

两种树：

    开发树                      发布树（GitHub main）
    model1-audit-archive/       capacity-not-detection-rate/
      01-规格/                    spec/
      02-方法/可重跑/             scripts/
      04-证据/主结果/             evidence/
      05-文档/投稿包/             paper/
      05-文档/论文/               paper-source/
      03-样本/外部语料/           （不分发）

用法：

    from _paths import root, ev, out, paper_dir, corpus_dir

    root()        -> 仓库根
    ev(name)      -> evidence/<name> 或 04-证据/主结果/<name>
    out(name)     -> 同上（历史别名）
    paper_dir()   -> paper/ 或 05-文档/投稿包
    corpus_dir()  -> 03-样本/外部语料（发布树里不存在，返回 None）
"""
import os

# (开发树名, 发布树名)
MAP = {
    "spec": ("01-规格", "spec"),
    "scripts": ("02-方法/可重跑", "scripts"),
    "evidence": ("04-证据/主结果", "evidence"),
    "paper": ("05-文档/投稿包", "paper"),
    "paper_src": ("05-文档/论文", "paper-source"),
    "corpus": ("03-样本/外部语料", None),      # 发布树里没有
}

# 用来认根的标记目录
_MARKERS = ["04-证据", "evidence"]


def _here():
    return os.path.dirname(os.path.abspath(__file__))


def root():
    """向上找含标记目录的祖先；找不到就用上一级。"""
    d = _here()
    for _ in range(6):
        for m in _MARKERS:
            if os.path.isdir(os.path.join(d, m)):
                return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return os.path.dirname(_here())


def dir_of(key):
    """返回某个逻辑目录的实际路径；发布树里没有的返回 None。"""
    dev, rel = MAP[key]
    r = root()
    for cand in (dev, rel):
        if not cand:
            continue
        p = os.path.join(r, cand.replace("/", os.sep))
        if os.path.isdir(p):
            return p
    return None


def ev(name):
    """证据文件路径。"""
    d = dir_of("evidence")
    return os.path.join(d, name) if d else os.path.join(root(), "evidence", name)


# 历史别名：很多脚本用的是 out()/g()
out = ev


def paper_dir():
    return dir_of("paper") or os.path.join(root(), "paper")


def scripts_dir():
    return dir_of("scripts") or _here()


def corpus_dir():
    """外部语料。发布树里没有 —— 返回 None，调用方要自己判断。"""
    return dir_of("corpus")


def is_release():
    """当前树是不是发布树（用来决定要不要报「语料缺失」）。"""
    return dir_of("corpus") is None


if __name__ == "__main__":
    print("root      = %s" % root())
    for k in MAP:
        print("%-10s = %s" % (k, dir_of(k)))
    print("release?  = %s" % is_release())
    print("ev('x')   = %s" % ev("x"))
