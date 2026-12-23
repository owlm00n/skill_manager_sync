# Bagu Interview Q&A Profile

## Purpose

Prepare a reader for a technical interview on one concept: the reader must be able to answer the interview question in their own words, explain the mechanism behind the answer, and show one concrete code example. This profile covers general technical Q&A (language rules, kernel basics, common concepts). It is not a bug retrospective and does not need an evidence chapter.

## Required Opening

- Open with the interview questions themselves (4~6, in the interviewer's voice), not with background.
- If a question refers to code, put a short background snippet right after the questions: give the struct, function and variable types first, so the reader knows how the code came about.
- Under each question, give the answer immediately in interview spoken style: conclusion first, then one or two sentences of explanation; point to a later chapter for the full derivation with「（展开见 3.x）」.
- Close chapter 1 with the one-sentence causal chain (主线) that the rest of the section follows.

## Required Structure

Use the following skeleton (section heading is `## <编号> <题>`; the five chapters are fixed):

```
## P0-XX {Topic}

### 1. 面试问答

### 2. 概念

#### 2.1 先把术语定清楚
#### 2.2 直觉与类比
#### 2.3 精确定义
#### 2.4 原理

### 3. 机制

### 4. 代码/配置

### 5. 我的笔记
```

## Teaching Rules

- Define every term before using it; define related terms in the same list (e.g. for `const`: type qualifier vs storage-class specifier, declarator, lvalue / modifiable lvalue, undefined behavior, top-level / low-level const).
- For each important concept: intuition and analogy first, then the precise definition, and explicitly state where the analogy stops.
- Keep one causal chain per section: name it at the end of chapter 1, walk it in chapter 3, return to it at the end of chapter 3.
- Use contrast tables for easily confused concepts (e.g. declaration-side const vs definition-side const).
- Never refer to a line of code without giving its context (struct, function, variable type) first.
- Any abstract judgment (same function / equivalent / compatible) needs a verifiable contrast: code that compiles against code that fails, or a measured result.
- No standard clause numbers (no §). No 「证据」 chapter. No 「能力边界」 chapter for P0 general concepts; a boundary chapter belongs only to P1 boundary-level domains (e.g. PMIC other).
- Do not substitute metaphor for mechanism.

## Style Rules

- Direct, precise Chinese; no greetings, filler, or emoji.
- H2 per section, H3 per chapter, H4 per sub-topic.
- Tag every code block with its language.
- Desensitize identifiers (`xxx_` prefix).
- Tables for comparisons and quick lookups.

## Depth Standard

Complete when the reader can answer all 4~6 interview questions in spoken words and retell the causal chain without reopening the document. No fixed word count.

## Anti-patterns

- Opening with a definition dump instead of the interview questions.
- Questions with no answers.
- A separate 「证据」 chapter or 「能力边界」 chapter in P0 material.
- Plain-language conclusions with no verifiable contrast or mechanism.
- Standard-clause numbers scattered across the text.
- Wall-of-text without tables or code.

## Confirmed Rules

- [2026-12-23] P0 体例：五章（面试问答 / 概念 / 机制 / 代码·配置 / 我的笔记）；第 1 章每题自带面试口语答案；概念章先定术语、类比写明边界、原理并入本章；不设「证据」「能力边界」章；不引用条款号。
- [2026-12-23] 抽象判断（同一函数 / 等价 / 兼容）必须给可验证的对照（编译过 / 编译不过，或实测结果），不能只给白话结论。
- [2026-12-23] 「能力边界」章只用于 P1 域篇的边界级档（PMIC 其他等）。

## 预览控制

```json
{
  "layout": "article",
  "density": "comfortable",
  "accent": "#667eea",
  "heading_style": "underlined",
  "show_metadata": true,
  "show_toc": false,
  "show_question": true,
  "show_intuition": true,
  "show_definition": true,
  "show_steps": true,
  "show_table": true,
  "show_callout": true,
  "show_faq": true,
  "show_glossary": true,
  "show_sources": false
}
```

## 样例文本

```json
{
  "title": "const 与指针：为什么这句赋值编译不过",
  "subtitle": "从三道面试题看：声明里的 const 与对象定义处的 const 各管什么",
  "audience": "准备嵌入式 / BSP 技术面的工程师",
  "updated": "2026-12-23",
  "question": "const char *p 和 char * const p 有什么区别？为什么 const struct xxx_config *cfg 下 cfg->timeout 改不了而 cfg 可以改指向？",
  "observation": "同一句写操作，有时编译报 assignment of read-only location，有时编译通过、运行看对象在哪。",
  "intuition": "const 像贴在类型上的只读标签：它约束走这条路的访问，不改变对象本身；标签只管一条路径，能不能真的改还要看对象所在的页是否只读。",
  "definition": "const 是类型限定符：声明里的 const 决定编译器拦不拦（表达式层），对象定义处的 const 决定运行时崩不崩（对象层）。",
  "steps": [
    "先把声明拆成说明符 + 声明符，定 const 写在 * 前还是后。",
    "再看编译器：赋值左边必须是可修改左值，const 类型不算。",
    "再看运行期：对象定义时带 const 的放进只读段，强转去写会段错误。"
  ],
  "table": {
    "headers": ["声明", "读作", "*p 可改", "p 可改"],
    "rows": [
      ["const char *p", "p 指向只读 char", "否", "是"],
      ["char * const p", "p 是只读指针，指向可写 char", "是", "否"],
      ["const char * const p", "两者都只读", "否", "否"]
    ]
  },
  "callout": "声明里的 const 决定编译器拦不拦；对象定义处的 const 决定运行时崩不崩。",
  "faq": [
    {"question": "把 const 强转掉再写会怎样？", "answer": "看对象定义处：定义时带 const（含字符串字面量）属于未定义行为，在只读页会 SIGSEGV；栈数组则能写进去。"},
    {"question": "void f(const int x) 和 void f(int x) 是同一个函数吗？", "answer": "是同一个：传值副本上的 const 不进函数类型，头文件带 const、源文件不带也合法。"}
  ],
  "glossary": [
    {"term": "类型限定符", "definition": "加在类型上改变读写约束的限定符：const、volatile、restrict、_Atomic；与存储类说明符（static 等）不是一回事。"},
    {"term": "可修改左值", "definition": "能放在赋值号左边的表达式；带 const 类型的不算。"},
    {"term": "未定义行为", "definition": "语言不规定结果的运行期操作。"}
  ],
  "sources": []
}
```
