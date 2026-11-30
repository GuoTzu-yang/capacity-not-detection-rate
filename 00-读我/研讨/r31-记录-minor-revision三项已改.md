# r31 · Minor revision（三个可执行的轻修项，全已改）

> 2026-11-30 · 议题 `r31-议题-只问裁决.md`
> 智谱 **裁决 Minor revision · 141 字符 · 201 秒 · `complete: false`（超时截断，但裁决与理由都在）**

---

## 1 裁决原文

> **Minor revision** —— 余量表把 0/250 从落点幸运钉成恒等式显形（**12 篇最低余量 1，条件全域满足，预测零失配**），循环认证从**伪辩护降为诚实边界**，**两条承重修复都过了线**；
> 但**证据强度一节仍无保留地列着 8-of-8、未交叉引用边界 D**，且**通用性措辞未动**，一轮轻修收尾。

**它给了裁决 + 三条具体的轻修项，而且每条都指向一个可定位的位置。**

---

## 2 三项，逐条改

### 2.1 「8-of-8 仍无保留地列着，未交叉引用边界 D」

**我查了，`all eight proof files regenerate` 出现在两处**：

| 位置 | 原文 | 改成 |
|---|---|---|
| **摘要** | `all eight proof files regenerate to identical judgement fields.` | `…identical judgement fields — **a check run with the audited system's own verifier, and therefore circular in the sense §11.2 boundary D states.**` |
| **§11.5** | `(a) The audited system's own verifier regenerates all eight proof files and finds identical judgement fields;` | `…identical judgement fields — **and this check is circular**, in exactly the way boundary D describes;` |

**它说得对**：**我在 §11.5 里花 2 252 字符承认了循环，却在摘要里无保留地报 8-of-8**——**那是最显眼的位置，也是审稿人第一个读到的地方。**

**这暴露我一种习惯**：**承认放在小字里，结论放在大字里。** **它一眼看出来了。**

### 2.2 「通用性措辞未动」

**全文 7 处用了 `generality claim`，措辞都是「does not survive」，太软。**

| 位置 | 原文 | 改成 |
|---|---|---|
| **摘要** | `The generality claim does not survive a second domain.` | **`The system's generality claim is false, and a second domain shows it.`** |
| **§1** | `A second validation domain.` + `The system's own claim to generality is structural:` | `A second validation domain, **and a claim that fails there**.` + `The system's generality claim is structural:` |
| **§1 贡献列表** | `structural generality does not imply semantic applicability, quantified on 34 external papers` | 后面补 `**— quantified on 34 external papers, where three of twelve text-only criteria fail on 100% of them**` |
| **§12 表** | `the system's generality claim, tested on 34 external papers, found partly false` | `the system's generality claim, **falsified** on 34 external papers` |
| **§13** | `First, the generality claim does not survive contact with a second domain.` | **`First, the system's generality claim is false, and a second domain shows it.`** |

**「does not survive」是什么强度？** —— **它是「没通过一项测试」，不是「命题为假」。**

**而我的证据是**：**3 项判据在 34 篇上 100% 失败，机制论证是「删除不能创造缺失的节」**——**那足以说「为假」，不必退到「没通过」。**

**这是「断言强度低于证据」的反向错误**——**我一直警惕断言超过证据，这次是断言低于证据。**

---

## 3 已改，已复核

| 项 | 结果 |
|---|---|
| 摘要 4 处、§11.5 1 处、§12/§13 2 处 | **7 处改动** |
| `claim_audit` | **163 条，`exit=0`** |
| 重编译 | **38 页，退出码 0，错误 0** |

---

## 4 这一条要记下来

**智谱给了 Minor revision，但它指出的两项不是「补实验」，是「排版级的诚实问题」**：

> **8-of-8 在摘要里无保留，循环承认藏在小字里。**

**而这个问题我自己反复检查过摘要**（第 31 轮还重写过一次），**从来没看见它**。

**原因**：**我检查摘要时看的是「数字对不对、结构全不全」，没看「哪个句子的断言强度与哪一段的边界声明不匹配」。**

**而这正是我论文自己的论点**：**「断言强度必须与证据强度对齐」——我在正文里做到了，在摘要里没做到。**

**这是第 12 个「检测器比被检测物更易错」的变体**，**只不过检测器是我自己的审阅习惯。**

---

## 5 下一步

**Minor revision 的三条已改完。** 可做的：

1. **再问一次裁决**，看是否升到 accept
2. **或转向别处**（标题仍待你拍板）

**我倾向第 1 项：一轮验证闭环。**
