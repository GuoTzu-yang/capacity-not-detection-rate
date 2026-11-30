# R11 复现（检索式原文，逐条重跑 web_search）

| # | query | 期望命中 |
|---|---|---|
| 1 | `Jahangirova Clark Harman Tonella test oracle assessment improvement ISSTA 2016` | ACM DL 10.1145/2931037.2931062 |
| 2 | `Barr Harman McMinn Shahbaz Yoo oracle problem software testing survey TSE 2015` | IEEE TSE 10.1109/TSE.2014.2372785 |
| 3 | `quantity ambiguity measurement unit referential scope detection scientific text` | Coram & Rips（认知科学） |
| 4 | `GRIM test statistical reporting error detection granularity` | scrutiny vignettes/grim.html |
| 5 | `numeric assertion verification population scope ambiguity NLP` | Findings IJCNLP 2025 |
| 6 | `automatic detection ambiguous denominator percentage claim text` | fak/report_arithmetic.go |
| 7 | `percentage claims population identification automated verification` | 同上 + Vlachos |
| 8 | `Vlachos Riedel Identification Verification Simple Claims Statistical Properties EMNLP 2015` | ACL D15-1312 |

## 核已在 R04/R06 里用过的两个

```powershell
# CLEF-2025 CheckThat! Task 3（数值断言评测）
# → out/archive/rounds/R04_controlled_injection/README.md 引了 dei.unipd.it 论文 PDF

# 不可分对（E1）的构造与反例
& $py -c "import json;d=json.load(open('out/indistinguishable-pair.json'));print(d['truth'],d['P1'],d['P2'],d['P3'])"
# 期望 {'E1': 'BROKEN', 'E2': 'OK'} True True True
```
