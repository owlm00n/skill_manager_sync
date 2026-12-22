# pmic lookat 指令

用于调试

## Purpose

记录 looa他指令，格式需要统一

## Required Structure

State the opening, main sections, evidence expectations, and closing sections required for this category.

## Style Rules

- Use precise language and a consistent information hierarchy.
- Keep the structure readable without decorative noise.
- Apply the category quality gate before delivery.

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
  "title": "pmic lookat 指令",
  "subtitle": "任务优先、可扫读、可验证的维测文档",
  "audience": "测试 / 软件 / 硬件工程师",
  "updated": "2026-12-22",
  "question": "如何安全复现、定位并验证问题？",
  "observation": "先确认适用范围、基线和前置材料。",
  "intuition": "",
  "definition": "每个操作都包含动作、期望结果和异常处理。",
  "steps": [
    "准备日志、版本与复现步骤。",
    "按顺序执行检查并记录实际结果。",
    "完成验证，必要时恢复基线并归档。"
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
      ]
    ]
  },
  "callout": "修改配置前确认影响范围，不要写入未经验证的寄存器值。",
  "faq": [
    {
      "question": "验证失败怎么办？",
      "answer": "恢复原始配置，保留证据并升级给负责人。"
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

## Confirmed Rules

- [2026-12-22] Profile created in Doc Studio.
