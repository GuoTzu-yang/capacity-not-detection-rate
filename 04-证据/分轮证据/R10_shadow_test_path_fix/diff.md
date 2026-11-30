# 可实施 diff：`verify._looks_self_proved` 加强

对 `model1-arch/verify.py`。未应用，仅给出改动。

```diff
--- a/verify.py
+++ b/verify.py
@@
-def _looks_self_proved(obj) -> bool:
-    """这份 JSON 是不是「拿论文自己的数当溯源表」？
-
-    第 122 轮（红队独立诊断 §3.5d）：`freeze.check_paper` 有
-    `_self_proving` 检查，`verify` 没有 —— 于是 A2 那条攻击
-    （用论文里的数生成冻结表，再让论文去这张表里「溯源」）
-    能绕过 verify 门。判据与 freeze 保持一致：条目全带 path 且
-    path 全是 self/paper/tex（或空）时，视为自证。
-    """
-    if not isinstance(obj, dict):
-        return False
-    items = obj.get("items")
-    if not isinstance(items, list) or not items:
-        return False
-    paths = [str((it or {}).get("path") or "") for it in items
-             if isinstance(it, dict)]
-    if not paths:
-        return False
-    return all(p.strip().lower() in ("", "self", "paper", "tex")
-               for p in paths)
+_VIRTUAL_PREFIX = frozenset({"derived", "self", "paper", "tex", ""})
+_HEAD_RE = re.compile(r"^([A-Za-z_]\w*)((?:\[\d+\])*)(?:\.(.*))?$")
+_SEG_RE = re.compile(r"^([^.\[\]]+)((?:\[\d+\])*)$")
+
+
+def resolve_frozen_path(path: str, base_dirs):
+    """把冻结表里的 path 解析成真实值；解析不出返回 None。
+
+    path 由 tools/freeze_paper_numbers.py 的 walk(obj, prefix=文件名) 产生：
+        dict 键    → f"{path}.{k}"
+        list 元素  → f"{path}[{i}]"
+    所以第一段就是文件名：data.n_commands → data.json["n_commands"]，
+    anatomy[0].total → anatomy.json[0]["total"]。
+    """
+    m = _HEAD_RE.match((path or "").strip())
+    if not m:
+        return None
+    fname = m.group(1)
+    if fname in _VIRTUAL_PREFIX:
+        return None
+    idx = [int(x) for x in re.findall(r"\[(\d+)\]", m.group(2) or "")]
+    rest = (m.group(3) or "").strip()
+    target = None
+    for bd in base_dirs:
+        cand = os.path.join(bd, fname + ".json")
+        if os.path.exists(cand):
+            target = cand
+            break
+    if not target:
+        return None
+    try:
+        cur = json.load(open(target, encoding="utf-8"))
+    except (OSError, json.JSONDecodeError):
+        return None
+    for i in idx:
+        try:
+            cur = cur[i]
+        except (IndexError, TypeError, KeyError):
+            return None
+    if rest:
+        for seg in rest.split("."):
+            m2 = _SEG_RE.match(seg)
+            if not m2 or not (isinstance(cur, dict) and m2.group(1) in cur):
+                return None
+            cur = cur[m2.group(1)]
+            for j in [int(x) for x in re.findall(r"\[(\d+)\]",
+                                                 m2.group(2) or "")]:
+                try:
+                    cur = cur[j]
+                except (IndexError, TypeError, KeyError):
+                    return None
+    return cur
+
+
+def _looks_self_proved(obj, base_dirs=None) -> bool:
+    """这份 JSON 是不是「拿论文自己的数当溯源表」？
+
+    第 122 轮（红队独立诊断 §3.5d）：`freeze.check_paper` 有
+    `_self_proving` 检查，`verify` 没有 —— 于是 A2 那条攻击
+    （用论文里的数生成冻结表，再让论文去这张表里「溯源」）
+    能绕过 verify 门。
+
+    第 R10 轮（影子测试）：原判据只查「path 是否全为 self/paper/tex/空」，
+    **从不校验 path 能否解析**。于是 path="x" 与 path="data.n_commands"
+    在判据上等价 —— 造一个 4 条编造数的表、path 填 x1..x4 即可通过。
+
+    加强判据：两条都算自证 ——
+      (a) 所有 path 都在 {self, paper, tex, 空}（与原版一致）
+      (b) **没有任何一条 path 能解析到真实文件字段**（新增）
+    """
+    if not isinstance(obj, dict):
+        return False
+    items = obj.get("items")
+    if not isinstance(items, list) or not items:
+        return False
+    paths = [str((it or {}).get("path") or "") for it in items
+             if isinstance(it, dict)]
+    if not paths:
+        return False
+    if all(p.strip().lower() in ("", "self", "paper", "tex") for p in paths):
+        return True
+    bd = base_dirs if base_dirs is not None else _FROZEN_BASE_DIRS
+    for p in paths:
+        if resolve_frozen_path(p, bd) is not None:
+            return False
+    return True
@@ def load_outputs(out_dir: str) -> list:
-                if _looks_self_proved(obj):
+                if _looks_self_proved(obj, [out_dir] + _FROZEN_BASE_DIRS):
                     continue
```

## 应用后必须做的验证

```powershell
$py = "C:\\Users\\21246\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe"
$env:PYTHONIOENCODING="utf-8"
cd model1-arch
& $py -c "import verify as V, json, io
fz=json.load(io.open('out/final/冻结数字.json',encoding='utf-8'))
print('现有表判自证？', V._looks_self_proved(fz,[  'out/final']))"
# 期望 False（不跳过）
& $py tests/run_all.py      # 344 s，期望全绿
& $py gate.py out/final     # 期望 numbers 仍 PASS
```
