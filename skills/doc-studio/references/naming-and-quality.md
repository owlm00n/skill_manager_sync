# Naming and Quality Gate

## Filename Grammar

```text
{id}_{type}_{topic}__{YYYYMMDD}.{ext}
```

### id

Use the bug ID, project/module slug, or `doc` when no business identifier exists.

- Lowercase ASCII letters, digits, dots, underscores, and hyphens.
- Must start with a letter or digit.
- Keep it short and stable.

### type

Use one controlled value:

`tutorial`, `study-notes`, `blog`, `note`, `analysis`, `postmortem`, `report`, `plan`, `meeting`, `decision`, `status`, `runbook`, `maintenance`, `troubleshooting`, `reference`, `api`, `deliverable`.

### topic

Use a specific lowercase ASCII slug joined with hyphens.

- Prefer 3 to 8 meaningful words.
- Do not use Chinese characters, spaces, `final`, `new`, `latest`, or arbitrary version numbers.
- Describe the content, not the file history.

### date

Use the local creation date in `YYYYMMDD` format.

### ext

Use `md`, `html`, `docx`, `pdf`, or `pptx` to match the authoritative format.

## Examples

```text
3661275_tutorial_d13m-clock-domain__20261221.md
pdphy_runbook_bit-rate-debug__20261222.html
kernel_note_clock-domain-basics__20261222.md
ums9360_analysis_pd-phy-drift__20261222.md
project-alpha_plan_bring-up-checklist__20261222.md
pdphy_api_register-reference__20261222.html
ums9360_deliverable_clock-domain-review__20261222.pdf
```

## Invalid Patterns

```text
教程.md
new doc.md
3661275_final_v2.md
3661275_tutorial_时钟域__20261221.md
```

## Automated Check

Run:

```bash
python scripts/validate_document.py <path> --type <type> --format <format>
```

The script checks file existence, non-empty content, filename grammar, type/format consistency, placeholder markers, and basic format structure.

## Manual Quality Gate

- Category and authoritative format match the request.
- Audience, purpose, and scope are clear.
- The selected profile's required sections are present.
- The document answers the reader's main question or supports the main task.
- Claims are supported by evidence or labeled as inference/background.
- Links and local paths resolve.
- Code blocks are language-tagged.
- No `TODO`, `TBD`, placeholder text, or unfinished section remains.
- HTML files are standalone, readable, navigable, and printable.
- Formal deliverables open and render correctly.
- The final filename follows the grammar.

## Completion Report

Use a compact report:

```text
类别：...
权威格式：...
文件：...
应用风格：...
委托 Skill：无 / ...
校验：通过 / 未通过（原因）
```

## Confirmed Rules

- [2026-12-22] Every generated document must pass automated and manual checks before completion is reported.
