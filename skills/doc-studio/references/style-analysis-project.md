# Analysis, Retrospective, and Project Profile

## Purpose

Help a reader make a decision, understand evidence, or track work. This profile is evidence-first and action-oriented, not tutorial-first.

## Analysis and Retrospective Structure

```markdown
# {Specific title}

## 1. 概要
## 2. 结论或决策
## 3. 证据链
## 4. 关键分析过程
## 5. 方案对比与取舍
## 6. 风险与不确定性
## 7. 行动项与负责人
## 8. 验证方式
## 9. 数据来源
```

Rules:

- Lead with the conclusion, confidence, and practical consequence.
- Make every major claim traceable to evidence.
- Separate direct observation, code evidence, inference, and missing information.
- Record alternatives considered and why they were rejected.
- State what would change the conclusion.
- Use action items with owners and dates when the document is meant to drive work.
- Avoid tutorial expansions unless the user asks for teaching material.

## Project, Plan, Meeting, and Decision Structure

```markdown
# {Specific title}

## 背景与目标
## 当前状态或决策
## 关键事项
## 风险与依赖
## 行动项
## 下一步
```

Rules:

- Record context, owner, date, status, and next action.
- Keep meeting notes focused on decisions and actions, not a transcript.
- Keep decision records focused on options, tradeoffs, and consequences.
- Keep plans focused on milestones, dependencies, risks, and verification.
- Use tables for owners, dates, statuses, and dependencies.

## Style and Format

- Markdown is the authoritative source.
- Use concise headings and tables.
- Avoid ceremonial introductions and repeated conclusions.
- Do not hide uncertainty behind confident wording.
- Link to source files and evidence instead of copying large irrelevant sections.

## Quality Checks

- The reader can find the conclusion or current status quickly.
- Evidence supports the conclusion and missing evidence is explicit.
- Action items have owners and dates when applicable.
- The document does not drift into an unrequested tutorial.
- The filename type matches the actual document purpose.

## Confirmed Rules

- [2026-12-22] Analysis documents default to Markdown and evidence-first structure; tutorial depth is a separate category, not the default for all reports.

## 预览控制

```json
{
  "layout": "dashboard",
  "density": "comfortable",
  "accent": "#667eea",
  "heading_style": "underlined",
  "show_metadata": true,
  "show_toc": false,
  "show_question": false,
  "show_intuition": false,
  "show_definition": false,
  "show_steps": false,
  "show_table": true,
  "show_callout": true,
  "show_faq": false,
  "show_glossary": false,
  "show_sources": true
}
```

## 样例文本

```json
{
  "title": "PD PHY 位速率漂移分析",
  "subtitle": "结论与证据优先，强调不确定性、行动项和决策记录",
  "audience": "项目评审人与技术负责人",
  "updated": "2026-12-22",
  "question": "平均准确，但短时不稳定",
  "observation": "测试表明平均位速率正确，但短时漂移超出限值。",
  "intuition": "先用一个日常类比建立直觉，再明确类比不适用的边界。",
  "definition": "代码路径不具备抖动调节能力，建议转入硬件时钟域排查。",
  "steps": [],
  "table": {
    "headers": [
      "维度",
      "结果",
      "证据"
    ],
    "rows": [
      [
        "平均频率",
        "正确",
        "#1 PASS"
      ],
      [
        "短时稳定度",
        "不足",
        "#2 FAIL"
      ],
      [
        "软件修复点",
        "当前无",
        "驱动与寄存器路径"
      ]
    ]
  },
  "callout": "置信度：高；缺失证据：晶振与负载电容实测。",
  "faq": [],
  "glossary": [],
  "sources": [
    "认证测试报告",
    "PMIC 驱动",
    "寄存器定义"
  ]
}
```
