#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 v2 计划取 25 篇新 arXiv 语料（现有 5 篇 + 25 = 30）

选择规则（可复现、无选择偏差）：
  arXiv API, cat:cs.CL, 按提交日期降序, 取前 25 篇
  查询 URL 与结果 ID 全部落盘，任何人可用同一 URL 复现

不按「我引过的论文」挑，因为那会引入选择偏差（我会挑我知道有数字的）。
"""
import io
import json
import os
import re
import time
import urllib.error
import urllib.request

M = r"C:\Users\21246\Documents\deepseek-harness\default-workspace\model1-arch"
OUT = os.path.join(M, "out", "external_corpus")
os.makedirs(OUT, exist_ok=True)

QUERY = ("http://export.arxiv.org/api/query?"
         "search_query=cat:cs.CL&start=0&max_results=25"
         "&sortBy=submittedDate&sortOrder=descending")
UA = "Mozilla/5.0 (compatible; research-fetch/1.0)"

print("查询：%s" % QUERY)
try:
    req = urllib.request.Request(QUERY, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        xml = r.read().decode("utf-8", "replace")
except (urllib.error.URLError, urllib.error.HTTPError, OSError) as e:
    print("✘ API 失败：%s" % str(e)[:100])
    raise SystemExit(1)

# 解析 <id>http://arxiv.org/abs/XXXX.XXXXXvN</id>
ids = re.findall(r"<id>http://arxiv\.org/abs/([^<]+)</id>", xml)
ids = [i.split("v")[0] for i in ids if re.match(r"\d{4}\.\d{4,5}", i)]
titles = re.findall(r"<title>([^<]+)</title>", xml)[1:]     # 第一个是 feed 标题
print("取到 %d 个 ID" % len(ids))
print()

rec = dict(query=QUERY, fetched_at=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           n_ids=len(ids), ids=ids,
           titles=[t.strip()[:120] for t in titles[:len(ids)]])
io.open(os.path.join(M, "out", "corpus_query_log.json"), "w",
        encoding="utf-8", newline="\n").write(
    json.dumps(rec, ensure_ascii=False, indent=1))
print("已写 out/corpus_query_log.json")
print()

ok = skip = fail = 0
for k, aid in enumerate(ids, 1):
    dst = os.path.join(OUT, aid + ".src")
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        print("  [%02d] %-12s 已有 %8d B" % (k, aid, os.path.getsize(dst)))
        skip += 1
        continue
    url = "https://arxiv.org/e-print/" + aid
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=90) as r:
            data = r.read()
        io.open(dst, "wb").write(data)
        print("  [%02d] %-12s ✔ %8d B  magic=%r"
              % (k, aid, len(data), data[:3]))
        ok += 1
    except (urllib.error.URLError, urllib.error.HTTPError, OSError) as e:
        print("  [%02d] %-12s ✘ %s" % (k, aid, str(e)[:60]))
        fail += 1
    time.sleep(1.2)          # 对 arXiv 客气一点

print()
print("新下载 %d，已有 %d，失败 %d" % (ok, skip, fail))
allf = [f for f in sorted(os.listdir(OUT)) if f.endswith(".src")]
print("语料目录现有 %d 个 .src" % len(allf))
