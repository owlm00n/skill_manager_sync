# Maintenance, Troubleshooting, and Reference Profile

## Purpose

Help a reader complete an operation, diagnose a failure, or look up reference information quickly.

## Authoritative Format

HTML is the authoritative source for this category. Do not treat the HTML file as a disposable render of Markdown.

Use `assets/maintenance-template.html` as the starting point when no project template exists.

## Required Qualities

- Produce a standalone HTML file by default, with embedded CSS and no required external assets.
- Use semantic HTML, a document language, a descriptive title, and a viewport declaration.
- Include metadata: audience, scope, owner or source, creation or update date, and applicable version.
- Provide navigation or a table of contents for longer documents.
- Use stable anchor IDs and working internal links.
- Include print styles and readable typography.
- Keep warnings, prerequisites, verification, and rollback visually distinct.
- Avoid decorative effects that reduce readability or increase maintenance cost.

## Task Document Structure

```markdown
# {Task or system name}

## 适用范围
## 前置条件
## 风险与注意事项
## 操作步骤
## 验证结果
## 失败处理与回滚
## 常见问题
## 参考信息
```

Each operation step should state the action, the expected result, and what to do if the result differs.

## Reference Document Structure

```markdown
# {API, parameter, or system reference}

## 概述
## 版本与适用范围
## 接口或参数总览
## 详细说明
## 示例
## 错误码与排查
## 变更记录
```

Reference content should be scannable: tables for parameters, code blocks for examples, and explicit boundaries for each value or behavior.

## HTML Quality Gate

- The file opens directly without a server.
- CSS is embedded or locally available.
- The title, language, and main heading are present.
- Navigation links resolve to existing anchors.
- No placeholder text, broken local links, or missing images remain.
- Tables do not overflow the viewport.
- Print output preserves headings, tables, and warnings.
- The content is useful without color or hover states.

## Confirmed Rules

- [2026-12-22] All maintenance, troubleshooting, and reference documents use HTML as the authoritative source in the first version.

## 预览控制

```json
{
  "layout": "maintenance",
  "density": "compact",
  "accent": "#667eea",
  "heading_style": "underlined",
  "show_metadata": true,
  "show_toc": true,
  "show_question": false,
  "show_intuition": false,
  "show_definition": false,
  "show_steps": true,
  "show_table": true,
  "show_callout": true,
  "show_faq": true,
  "show_glossary": false,
  "show_sources": true
}
```

## 样例文本

```json
{
  "title": "PD PHY 位速率排查手册",
  "subtitle": "任务优先、可扫读、可验证的 HTML 维测文档",
  "audience": "测试 / 软件 / 硬件工程师",
  "updated": "2026-12-22",
  "question": "",
  "observation": "用于定位 TEST.PD.PHY.ALL.1#2 位速率漂移失败，适用于 UMS9360 平台。",
  "intuition": "",
  "definition": "每个操作步骤都包含动作、期望结果和异常处理。",
  "steps": [
    "准备 LeCroy 报告、基线版本和复现步骤。",
    "对比 #1、#2、#3 子项，确认“平均准、短时抖”。",
    "检查 PMIC 时钟模式与 efuse 校准路径。",
    "测量 BMC 位流周期抖动并完成回归。"
  ],
  "table": {
    "headers": [
      "检查项",
      "期望结果",
      "实际结果"
    ],
    "rows": [
      [
        "平均位速率",
        "#1 PASS",
        "待填写"
      ],
      [
        "短时漂移",
        "#2 PASS",
        "待填写"
      ],
      [
        "连续模式",
        "#3 PASS",
        "待填写"
      ]
    ]
  },
  "callout": "修改时钟配置前确认是否影响 PD 协商与认证结果；不要直接写入未验证的寄存器值。",
  "faq": [
    {
      "question": "验证失败怎么办？",
      "answer": "恢复原始 PMIC 配置与基线镜像，保留报告和测量数据。"
    }
  ],
  "glossary": [],
  "sources": [
    "测试报告",
    "寄存器定义",
    "内核日志"
  ]
}
```
