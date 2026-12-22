---
name: doc-studio
description: Create, revise, and validate documents across tutorials, notes, blogs, analyses, project records, maintenance guides, references, and formal deliverables. Use automatically for document-writing requests or explicitly with /doc-studio; routes by document type, selects MD/HTML/DOCX/PDF/PPT, delegates to specialized skills, and enforces naming and quality checks.
argument-hint: "[document type] <topic or source material>"
---

# Doc Studio

## Mission

Act as the routing and quality layer for document creation. Classify the requested document, select the correct style and authoritative format, reuse specialized skills when appropriate, and verify the final artifact before reporting completion.

## Non-negotiable Defaults

- Use Markdown as the authoritative source for learning material, blogs, notes, analyses, and project records.
- Use HTML as the authoritative source for maintenance, troubleshooting, and reference documents.
- Use DOCX, PDF, or PPTX for formal deliverables and delegate generation to the relevant Office or presentation skill.
- Name files as `{id}_{type}_{topic}__{YYYYMMDD}.{ext}`.
- Ask the user to choose a category when the request is ambiguous.
- Tell the user which specialized skill will be used before delegating.
- Confirm new style preferences with the user before updating a style profile.
- Run the quality gate and output a short completion report for every generated document.

## Workflow

1. **Classify the document.** Use `references/document-types.md`. If two categories remain plausible, present the candidates and their default formats, then ask the user to choose.
2. **Select the authoritative format.** Apply the category default unless the user explicitly overrides it. Do not treat HTML as a temporary render when the category requires HTML as the source.
3. **Choose the generation owner.** If a specialized skill matches, announce the delegation and let that skill perform vertical generation. Otherwise, generate directly with Doc Studio.
4. **Load the matching style profile.** Read only the relevant file from `references/`.
5. **Fill missing inputs.** Confirm audience, purpose, depth, target directory, and source material only when they are not already clear. Do not interrogate the user about details that can be inferred.
6. **Draft the document.** Follow the selected profile, the naming rules, and the evidence rules. Keep measured facts, inferences, and general background distinguishable.
7. **Validate the artifact.** Run `scripts/validate_document.py` against the final file, then perform the profile-specific manual checks in `references/naming-and-quality.md`.
8. **Report completion.** State the category, authoritative format, final path, applied profile, delegated skill if any, and validation result.

## Routing and Delegation

Use `references/document-types.md` as the authoritative routing table.

Typical delegation targets:

- Blog or personal note: `blog` when available.
- Bug information, analysis, or retrospective: `bug-core`, `bug-hub`, `pd_auth_analyse`, or `bug-retro` when available.
- Protocol visualization: `protocol-parser` when available.
- DOCX or spreadsheet deliverable: the available Office skill.
- PDF or presentation deliverable: the available presentation skill, including `Presentations`, `Powerpoint-PPTX`, or `Unisoc-PPT` when appropriate.

Delegation does not transfer naming or quality responsibility. Doc Studio still checks the final artifact.

If no specialized skill is available, use the relevant Doc Studio profile. For binary formal deliverables, do not fabricate a file; ask for an available generation tool or skill.

## Naming

Apply `{id}_{type}_{topic}__{YYYYMMDD}.{ext}` exactly.

- `id`: bug ID, project/module slug, or `doc` when no business identifier exists.
- `type`: controlled value from `references/document-types.md`.
- `topic`: specific lowercase ASCII slug joined with hyphens.
- `YYYYMMDD`: local creation date.
- `ext`: `md`, `html`, `docx`, `pdf`, or `pptx`.

See `references/naming-and-quality.md` for examples and invalid patterns.

## Feedback Loop

When the user gives a reusable style correction:

1. Restate it as one candidate rule.
2. Ask whether to add it to the relevant profile.
3. After confirmation, append it under `## Confirmed Rules` with an absolute date.
4. Do not write the rule to memory or unrelated global configuration.

## Style Studio

Use the local Style Studio when the user wants to browse document styles visually or edit rule profiles without opening Markdown files directly.

Start it from the skill directory:

```bash
python start-studio.py
```

The command starts a loopback-only local service and opens the default browser. The page provides:

- Category and profile browsing, search, creation, rename, and deletion.
- Structured preview controls and editable sample text with live draft rendering.
- Light and dark previews generated from the same local rules.
- Section-level rule editing with atomic write-back to `references/style-*.md`.
- Local file and folder opening through the loopback service.
- Document import, evidence-backed candidate rule extraction, and explicit confirmation before import.
- Source viewing and copying.

`预览控制` and `样例文本` are the deterministic preview drivers. Other profile sections remain AI-facing semantic rules; the UI labels both kinds instead of pretending that arbitrary prose can be rendered literally.

Deleted categories and profiles are moved to `assets/studio/.trash/` for recovery. Do not expose the service to non-loopback addresses. The page and API are local tools, not public web endpoints.

## Resources

- `references/document-types.md`: category, format, depth, and delegation routing.
- `references/style-learning.md`: progressive tutorial and concept-teaching profile.
- `references/style-blog-notes.md`: blog and personal-note profile.
- `references/style-analysis-project.md`: analysis, retrospective, and project-record profile.
- `references/style-maintenance-reference.md`: authoritative HTML profile for maintenance and reference material.
- `references/style-formal-delivery.md`: DOCX, PDF, and PPTX delivery profile.
- `references/naming-and-quality.md`: naming grammar, quality gate, and report format.
- `assets/maintenance-template.html`: standalone accessible HTML starting point.
- `assets/studio/`: local style management page, catalog, and minimal preview samples.
- `start-studio.py`: local Style Studio launcher.
- `scripts/studio_server.py`: loopback-only API and static server for Style Studio.
- `scripts/validate_document.py`: deterministic filename, file, and basic structure validation.
