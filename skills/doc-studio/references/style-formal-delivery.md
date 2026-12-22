# Formal Delivery Profile

## Purpose

Produce audience-ready DOCX, PDF, or PPTX deliverables with consistent structure and presentation quality.

## Ownership and Delegation

Doc Studio owns audience analysis, structure, style constraints, naming, and acceptance checks. The available Office or presentation skill owns binary generation.

Before delegation, tell the user which skill will be used. If no suitable skill or tool is available, ask the user to provide one; do not claim to have created a valid binary file.

## Required Inputs

Confirm only the missing items:

- Audience and purpose.
- Single key message or desired decision.
- Requested format and page/slide range.
- Corporate template or brand requirements.
- Source material and citation requirements.
- Delivery language.

## DOCX Profile

- Use a clear title, document metadata, hierarchical headings, and consistent body styles.
- Include an executive summary for reports and appendices for detailed evidence.
- Use tables for comparisons and action items.
- Include page numbers and a table of contents for longer documents.
- Avoid manual spacing hacks and unresolved comments or tracked changes.

## PDF Profile

- Generate from the authoritative source or document tool.
- Preserve selectable text, bookmarks, links, and readable tables.
- Check for clipped content, missing fonts, and broken pagination.
- Treat the PDF as the final delivery artifact, not as an editable source.

## PPTX Profile

- Use one main message per slide.
- Prefer situation, insight, and action over paragraph-heavy slides.
- Use visuals to explain mechanism, comparison, or evidence.
- Keep source notes and detailed evidence in speaker notes or an appendix.
- Check alignment, overflow, font substitution, and slide order.

## Quality Gate

- The file opens in the relevant viewer or editor.
- Page or slide count matches the requested range.
- No placeholder, overflow, missing font, or broken link is visible.
- The audience and purpose are clear from the opening.
- Claims and citations match the source material.
- The filename uses the `deliverable` type and the correct extension.

## Confirmed Rules

- [2026-12-22] Formal deliverables are included in Doc Studio style management, while binary generation is delegated to specialized Office or presentation skills.

## 预览控制

```json
{
  "layout": "paper",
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
  "show_callout": false,
  "show_faq": false,
  "show_glossary": false,
  "show_sources": true
}
```

## 样例文本

```json
{
  "title": "PD PHY 时钟域稳定性分析",
  "subtitle": "面向项目评审 · 结论、证据与行动建议",
  "audience": "项目评审人与技术负责人",
  "updated": "2026-12-22",
  "question": "平均准确，但短时不稳定",
  "observation": "测试表明平均位速率正确，但短时漂移超出限值。",
  "intuition": "",
  "definition": "代码路径不具备抖动调节能力，建议转入硬件时钟域排查。",
  "steps": [],
  "table": {
    "headers": [
      "维度",
      "结果"
    ],
    "rows": [
      [
        "平均频率",
        "正确"
      ],
      [
        "短时稳定度",
        "不足"
      ],
      [
        "软件修复点",
        "当前无"
      ]
    ]
  },
  "callout": "",
  "faq": [],
  "glossary": [],
  "sources": [
    "认证测试报告",
    "内核日志",
    "PMIC 驱动",
    "寄存器定义"
  ]
}
```
