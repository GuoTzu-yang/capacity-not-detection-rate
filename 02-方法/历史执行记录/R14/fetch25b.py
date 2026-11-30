#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""取第二批 arXiv 语料：目标 55 篇（现有 30 + 新 25）

用 start=25 跳过第一批，并跳过已下载的 ID（arXiv 最新提交会漂移，可能重复）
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

have = {f[:-4] for f in os.listdir(OUT) if f.endswith(".src")}
print("已有 %d 篇" % len(have))

WANT = 25                    # 新增目标
QUERY = ("http://export.arxiv.org/api/query?"
         "search_query=cat:cs.CL&start=25&max_results=45"
         "&sortBy=submittedDate&sortOrder=descending")
UA = "Mozilla/5.0 (compatible; research-fetch/1.0)"

print("查询：%s" % QUERY)
req = urllib.request.Request(QUERY, headers={"User-Agent": UA})
with urllib.request.urlopen(req, timeout=90) as r:
    xml = r.read().decode("utf-8", "replace")

ids = [i.split("v")[0]
       for i in re.findall(r"<id>http://arxiv\.org/abs/([^<]+)</id>", xml)]
ids = [i for i in ids if re.match(r"\d{4}\.\d{4,5}", i)]
new = [i for i in ids if i not in have][:WANT]
print("API 返回 %d 个，其中未下载 %d 个，取前 %d 个"
      % (len(ids), len([i for i in ids if i not in have]), len(new)))
print()

ok = fail = 0
for k, aid in enumerate(new, 1):
    dst = os.path.join(OUT, aid + ".src")
    try:
        req = urllib.request.Request("https://arxiv.org/e-print/" + aid,
                                     headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read()
        io.open(dst, "wb").write(data)
        print("  [%02d] %-12s ✔ %9d B" % (k, aid, len(data)))
        ok += 1
    except (urllib.error.URLError, urllib.error.HTTPError, OSError) as e:
        print("  [%02d] %-12s ✘ %s" % (k, aid, str(e)[:55]))
        fail += 1
    time.sleep(1.2)

allf = sorted(f[:-4] for f in os.listdir(OUT) if f.endswith(".src"))
print()
print("新下载 %d，失败 %d；语料目录现有 %d 篇" % (ok, fail, len(allf)))

# 记录查询（可复现）
qlog = os.path.join(M, "out", "corpus_query_log2.json")
io.open(qlog, "w", encoding="utf-8", newline="\n").write(json.dumps(
    dict(query=QUERY, fetched_at=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
         added=new, n_total=len(allf), all_ids=allf),
    ensure_ascii=False, indent=1))
print("已写 out/corpus_query_log2.json")
