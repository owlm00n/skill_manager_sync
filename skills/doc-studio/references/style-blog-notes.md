# Blog and Personal Note Profile

## Purpose

Preserve the user's personal writing style for publishable blog posts and continuously revised notes.

## Delegation First

If the `blog` skill is available, announce that it will be used and delegate the writing task to it. Doc Studio retains naming and final quality checks.

If no blog skill is available, use this profile and ask for a reference sample only when the user's preferred voice is unclear.

## Blog Defaults

- Use Markdown as the authoritative source.
- Open with substantive context: what the thing is, why it matters, and what problem the document solves.
- Avoid greetings, welcomes, and generic prefaces.
- Prefer practical detail, code, commands, tables, and concrete examples.
- Use a clear title and hierarchical headings.
- Keep the tone objective, precise, and personal without adding ceremony.
- End when the content is complete; add references for deep technical articles.
- Do not add emoji, engagement bait, or filler conclusions.

## Note Defaults

- Optimize for future retrieval and revision, not publication polish.
- Include a short metadata block when useful: topic, status, updated date, related links.
- Use stable headings and preserve the user's existing structure when revising.
- Separate reusable knowledge from temporary task state.
- Prefer links to source material over copied background.

## Quality Checks

- The voice remains consistent with the user's prior writing or the `blog` skill rules.
- The title is specific and searchable.
- Code blocks are language-tagged and examples are usable.
- No placeholder links or invented references appear.
- The file is valid Markdown and follows the naming grammar.

## Confirmed Rules

- [2026-12-22] Personal blog notes must remain continuously editable Markdown; do not convert them to HTML by default.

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
  "show_faq": false,
  "show_glossary": false,
  "show_sources": true
}
```

## 样例文本

```json
{
  "title": "把一次 PD PHY 排查写成可复用笔记",
  "subtitle": "问题导向、低仪式感，方便持续修订",
  "audience": "未来需要检索和复用的自己",
  "updated": "2026-12-22",
  "question": "为什么平均频率正确，短时漂移却仍然失败？",
  "observation": "先记录现象和复现条件，再保留证据路径，避免把一次排查写成孤立结论。",
  "intuition": "笔记先回答“发生了什么”，再回答“我如何判断”，最后回答“下次从哪里继续”。",
  "definition": "可复用知识应与临时任务状态分开，链接来源而不是复制大段背景。",
  "steps": [
    "记录问题、版本和复现步骤。",
    "保存报告、日志和关键代码位置。",
    "补充结论、误区与下一步。"
  ],
  "table": {
    "headers": [
      "内容",
      "用途"
    ],
    "rows": [
      [
        "现象与证据",
        "快速恢复上下文"
      ],
      [
        "结论与边界",
        "避免重复排查"
      ],
      [
        "来源与待办",
        "方便继续验证"
      ]
    ]
  },
  "callout": "个人笔记不需要仪式感，但需要稳定的检索结构。",
  "faq": [],
  "glossary": [],
  "sources": [
    "原始测试报告",
    "内核日志",
    "相关代码链接"
  ]
}
```
