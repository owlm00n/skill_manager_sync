# Learning, Tutorial, and Principle Profile

## Purpose

Teach a reader who does not yet have the necessary mental model. The document must expose the analysis path, not only the final conclusion.

## Required Opening

State the intended reader, the learning goal, the scope, and any companion conclusion document. Begin with the problem or observation that creates the need to learn.

Prefer this pattern:

1. Show the confusing conclusion, symptom, or question.
2. Convert it into explicit reader questions.
3. Promise the mental model the reader will gain.

## Required Structure

Use the following skeleton when it fits the subject:

```markdown
# {Specific title}

> 读者：...
> 目标：...
> 范围：...
> 配套文档：...

## 0. 这份文档解决什么问题
## 1. 先看懂现象、测试或问题
## 2. 必要的基础概念，术语，解释
## 3. 完整链路或机制
## 4. 代码、配置或实现细节
## 5. 能力边界与常见误解
## 6. 深入原理：为什么会这样
## 7. 证据链回顾
## 8. FAQ
## 9. 术语表
## 10. 数据来源与不确定性说明
```

Adapt section names to the subject, but preserve the learning progression.

## Teaching Rules

- Introduce a concept when it becomes necessary, not as an encyclopedia dump.
- For each important concept, provide: intuition, precise definition, role in the causal chain, and a concrete example.
- Use analogies to create intuition, then explicitly state where the analogy stops.
- Separate accuracy from stability, fixed configuration from runtime behavior, and measured facts from general principles when those distinctions matter.
- Use contrast tables for concepts that are easily confused.
- Return to the central causal chain after major digressions.
- Explain why an obvious software or engineering action does not solve the problem when that is the key insight.
- Include FAQ entries for the questions the target reader is most likely to ask next.
- Include a glossary when the document introduces many terms.
- Link to source material and distinguish direct evidence from explanatory background.

## Style Rules

- Use direct, precise Chinese or the user's requested language.
- Avoid greetings, filler, and generic prefaces.
- Avoid unexplained jargon and wall-of-text conclusions.
- Use H2 and H3 for navigation; reserve H1 for the document title.
- Use tables for comparisons and summaries.
- Tag every code block with its language.
- Do not use emoji unless the user requests it.

## Depth Standard

The document is complete when the target reader can retell the causal chain in their own words and answer the core “why” questions without reopening the source report. Do not impose a fixed word count.

## Anti-patterns

- Conclusion first with no analysis path.
- Defining every term before explaining the problem.
- Mixing measured facts, hypotheses, and generic background without labels.
- Repeating the same conclusion without adding mechanism or evidence.
- Adding FAQ or glossary sections that do not answer real reader questions.

## Confirmed Rules

- [2026-12-22] Use the Bug 3661275 tutorial as the positive structural reference: question-driven opening, progressive causal chain, intuition before precision, FAQ, glossary, and traceable sources.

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
  "show_sources": true
}
```

## 样例文本

```json
{
  "title": "为什么位速率会和时钟有关",
  "subtitle": "从测试现象出发，理解“平均频率正确但短时漂移超标”",
  "audience": "对硬件时钟概念不熟悉的软件工程师",
  "updated": "2026-12-22",
  "question": "位速率不是配置值吗，为什么最后会回到晶振和时钟？",
  "observation": "#1 平均位速率 PASS，#2 短时漂移 FAIL，#3 连续模式 PASS。平均值对，瞬时值不稳。",
  "intuition": "把时钟想象成节拍器：分频系数决定档位，时钟源稳定度决定节拍是否均匀。",
  "definition": "准确度回答“平均偏多少”，稳定度回答“随时间波动多大”。BMC 位周期由发送时钟经分频得到。",
  "steps": [
    "先看懂 #1 PASS + #2 FAIL 的组合。",
    "再区分准确度与稳定度。",
    "沿 BMC 位周期、分频、时钟源、efuse 的链路追溯。"
  ],
  "table": {
    "headers": [
      "概念",
      "回答的问题",
      "能否由软件修复"
    ],
    "rows": [
      [
        "准确度",
        "平均偏多少",
        "可校准固定偏差"
      ],
      [
        "稳定度",
        "短时波动多大",
        "无法消除运行时抖动"
      ],
      [
        "分频档位",
        "目标频率是多少",
        "只改变目标值"
      ]
    ]
  },
  "callout": "trim 修固定偏差，不修运行期的随机波动。",
  "faq": [
    {
      "question": "换一个分频档位能解决吗？",
      "answer": "换档位改变目标频率，不改变时钟源本身的短时稳定度。"
    }
  ],
  "glossary": [
    {
      "term": "BMC",
      "definition": "自同步编码，位周期由发送端时钟决定。"
    },
    {
      "term": "jitter / drift",
      "definition": "描述时钟随时间波动的不同频段。"
    }
  ],
  "sources": [
    "测试报告",
    "寄存器配置",
    "代码路径",
    "通用时钟原理"
  ]
}
```
