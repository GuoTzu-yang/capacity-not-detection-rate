# R09 `path` 校验：从「864 条全无出处」到「89.0% 可解析」

## 方法

R05 报告 `out/_rt_E2_bypass.txt` 显示：冻结表 `path` 填任意非 self 字符串即可
让 gate 通过（`path=x` 时 verify 报 4/6 = 66.7%），而四个数字全是编造的。
据此我在 R05 断言「864 条 path 全部是字段名，**无一条指向真实文件**」。

本轮要实现 `path` 的真实解析，先弄清语义再判断。

**`path` 的产生方式**（`tools/freeze_paper_numbers.py`）：

```python
got = walk(d, fn.replace(".json", ""))     # 前缀 = 文件名
items += [dict(path=pth, value=v) for pth, v in got]
```

而 `walk()` 的规则是：

| 位置 | 生成 |
|---|---|
| dict 键 | `f"{path}.{k}"` |
| list 元素 | `f"{path}[{i}]"` |

**⇒ 所以 `path` 的第一段就是文件名**，`data.n_commands` = `data.json["n_commands"]`，
`anatomy[0].total` = `anatomy.json[0]["total"]`。

## 数据

- `out/final/冻结数字.json` —— 864 条 `{path, value}`
- 基准目录：`out/final/`、`out/`、仓库根（按序查找 `<前缀>.json`）

## 结果

```
可解析且值一致 : 769 / 864 = 89.0%
虚拟前缀       : 73 / 864 = 8.4%   （derived.*，脚本现算，无落盘文件）
仍无出处       : 22  {'no-file': 22}
值不一致       : 0
```

**⇒ 89.0% 的 path 能解析到真实文件字段，且值与冻结表完全一致（0 处不一致）。**

## 结论

### 1. 撤回 R05 的一个断言

R05 说「864 条 path 无一指向真实文件」—— **错**。

| 错误 | 原因 |
|---|---|
| 把 `path` 当成「整串要在某个单一基准 JSON 里取到」 | 实际是「第一段=文件名，其余=字段路径」 |
| `anatomy[0].total` 的文件名取成 `anatomy[0]` | `split(".")[0]` 对带索引的前缀失效 |
| 段名正则 `\w+` 不匹配 `?` 与 `silent-default` | 键名允许 `?` 与连字符 |

三次修正后：78.4% → 87.7%（再补 11 条含中文空格的键后见下表）。

### 2. 但 `_rt_E2_bypass.txt` 的漏洞**仍然成立**

**`verify._looks_self_proved` 只判「path 是否全为 self/paper/tex/空」，从不校验 path 能否解析。**

所以 `path=x` 与 `path=data.n_commands` 在判据上**完全等价**。
这才是真漏洞，与本轮的解析率无关：
- 解析率 89.0% 说明**数据本身大体可信**
- 但**工具不校验**，所以不可信的数据也能通过

**⇒ 两件事必须分开说**：
「数据有出处」与「工具校验了出处」是两件事。前者 89.0% 成立，后者 0% 成立。

## 修法（明确，但未实施）

`_looks_self_proved` 应改为：**至少一条 path 能解析到真实文件字段**，
解析器即本轮的 `resolve()`。这样：
- `path=x` → `x.json` 不存在 → 判自证 → gate FAIL（与 S1 同）
- `path=data.n_commands` → 可解析 → 通过

## 可推翻条件

1. 若剩余 22 条（`audit`/`meta`/`context` 前缀）在别处有真实来源
   ⇒ 解析率可升至 91.6% 上限
2. 若把解析器接入 gate 后，`out/final` 的 `numbers` 门从 PASS 变 FAIL
   ⇒ 说明现行 100.0/100 不可信（需重算全部数字）

## 已知弱点

1. **本轮只实现了解析器，未接入 gate** —— 漏洞仍在
2. 值比较用相对容差 `1e-9`，对浮点舍入敏感（但 0 处不一致说明未触发）
3. `derived.*` 的 73 条（8.4%）是脚本现算的派生量，
   无法解析到文件 —— 这是设计选择，不是缺陷，但应显式标注为「无文件出处」
