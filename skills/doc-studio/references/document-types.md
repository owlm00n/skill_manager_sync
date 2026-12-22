# Document Types and Routing

## Routing Table

| Category | Typical requests | Authoritative format | Allowed type values | Default depth | Style profile | Common delegation |
|---|---|---|---|---|---|---|
| Learning / tutorial / principle | 教程、教材模式、原理讲解、概念拆解、学习笔记 | MD | `tutorial`, `study-notes` | Progressive; enough for the reader to retell the causal chain | `style-learning.md` | Usually none |
| Blog / personal note | 博客、个人笔记、长期维护的笔记 | MD | `blog`, `note` | Personal and concise; depth follows the note purpose | `style-blog-notes.md` | `blog` when available |
| Analysis / retrospective / project | 分析报告、复盘、方案、计划、会议纪要、决策记录、周报 | MD | `analysis`, `postmortem`, `report`, `plan`, `meeting`, `decision`, `status` | Evidence-first and complete without tutorial padding | `style-analysis-project.md` | `bug-core`, `bug-hub`, `pd_auth_analyse`, `bug-retro` when matched |
| Maintenance / troubleshooting / reference | 操作手册、维护指南、排障手册、API 参考、参数说明 | HTML | `runbook`, `maintenance`, `troubleshooting`, `reference`, `api` | Task-first, scannable, verification-oriented | `style-maintenance-reference.md` | Usually none; `protocol-parser` only for protocol visualization |
| Formal delivery | 正式报告、客户交付、打印文档、PDF、幻灯片 | DOCX, PDF, PPTX | `deliverable` | Audience-first, polished, suitable for the target medium | `style-formal-delivery.md` | Office or presentation skill |

## Decision Order

1. If the request is for a formal deliverable, use the formal-delivery route.
2. If the request is for operating, maintaining, troubleshooting, or looking up information, use HTML.
3. If the request is for a blog or personal note, use the blog/note route.
4. If the request is primarily for learning or explaining why something works, use the learning route.
5. If the request is primarily for deciding, reporting, planning, or recording evidence, use the analysis/project route.
6. If the intent remains ambiguous, ask the user to choose between the remaining categories.

## Format Overrides

A user may explicitly override the default format. Record the override in the completion report. Do not silently change the authoritative source format.

For maintenance and reference documents, HTML remains the authoritative source even when a PDF or MD copy is also produced. For formal deliverables, the requested binary format is authoritative.

## Depth Defaults

- Learning: build intuition, define concepts, explain mechanism, show evidence, answer likely questions.
- Blog/note: preserve personal voice and avoid ceremonial sections.
- Analysis/project: lead with the decision or conclusion, then evidence, uncertainty, and actions.
- Maintenance/reference: optimize for task completion and lookup, not narrative flow.
- Formal delivery: optimize for the audience and medium; remove internal deliberation.
