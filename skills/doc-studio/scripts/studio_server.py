#!/usr/bin/env python3
import argparse
import json
import os
import re
import secrets
import shutil
import tempfile
import threading
import webbrowser
from copy import deepcopy
from datetime import datetime
from html import escape
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import markdown

SKILL_DIR = Path(__file__).resolve().parents[1]
REFERENCES_DIR = SKILL_DIR / "references"
STUDIO_DIR = SKILL_DIR / "assets" / "studio"
CATALOG_PATH = STUDIO_DIR / "catalog.json"
TRASH_DIR = STUDIO_DIR / ".trash"
PREVIEW_CSS = (STUDIO_DIR / "preview.css").read_text(encoding="utf-8")
TOKEN = secrets.token_urlsafe(24)
MAX_BODY = 2_000_000
STATE_LOCK = threading.RLock()
FORMATS = {"md": "Markdown", "html": "HTML", "formal": "DOCX / PDF / PPTX"}
BOOL_CONTROLS = {
    "show_metadata", "show_toc", "show_question", "show_intuition",
    "show_definition", "show_steps", "show_table", "show_callout",
    "show_faq", "show_glossary", "show_sources",
}


class StudioError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


class HtmlSanitizer(HTMLParser):
    allowed_tags = {
        "p", "br", "strong", "em", "ul", "ol", "li", "table", "thead",
        "tbody", "tr", "th", "td", "code", "pre", "blockquote", "h1",
        "h2", "h3", "h4", "h5", "h6", "a", "hr",
    }
    blocked_tags = {
        "script", "style", "iframe", "object", "embed", "form", "input",
        "button", "textarea", "select", "option", "link", "meta",
    }
    allowed_attrs = {
        "a": {"href", "title"}, "code": {"class"}, "ol": {"start"},
        "td": {"colspan", "rowspan"}, "th": {"colspan", "rowspan"},
    }

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.output = []
        self.blocked = 0

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in self.blocked_tags:
            self.blocked += 1
            return
        if self.blocked or tag not in self.allowed_tags:
            return
        safe_attrs = []
        for key, value in attrs:
            key = key.lower()
            if key not in self.allowed_attrs.get(tag, set()):
                continue
            value = value or ""
            if key == "href" and value.strip().lower().startswith(("javascript:", "data:")):
                continue
            safe_attrs.append(f' {key}="{escape(value, quote=True)}"')
        self.output.append(f"<{tag}{''.join(safe_attrs)}>")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag.lower() in self.allowed_tags and not self.blocked:
            self.output.append(f"</{tag.lower()}>")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in self.blocked_tags:
            self.blocked = max(0, self.blocked - 1)
            return
        if not self.blocked and tag in self.allowed_tags:
            self.output.append(f"</{tag}>")

    def handle_data(self, data):
        if not self.blocked:
            self.output.append(escape(data))


class VisibleTextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.blocked = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.blocked += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.blocked = max(0, self.blocked - 1)

    def handle_data(self, data):
        if not self.blocked:
            self.parts.append(data)


def sanitize_html(text):
    parser = HtmlSanitizer()
    parser.feed(text)
    parser.close()
    return "".join(parser.output)


def visible_text(text):
    if re.search(r"<\s*(?:html|p|div|h[1-6]|body)\b", text, re.I):
        parser = VisibleTextParser()
        parser.feed(text)
        return "\n".join(part.strip() for part in parser.parts if part.strip())
    return text


def load_catalog():
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def atomic_write(path, text):
    fd, temp_name = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def write_catalog(catalog):
    atomic_write(CATALOG_PATH, json.dumps(catalog, ensure_ascii=False, indent=2) + "\n")


def render_markdown(text):
    rendered = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])
    return sanitize_html(rendered)


def find_h2_sections(text):
    sections = []
    offset = 0
    fence = None
    for line in text.splitlines(keepends=True):
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
        elif fence is None and line.startswith("## "):
            title = line[3:].strip()
            body_start = offset + len(line)
            sections.append({"title": title, "start": offset, "body_start": body_start})
        offset += len(line)
    for index, section in enumerate(sections):
        section["end"] = sections[index + 1]["start"] if index + 1 < len(sections) else len(text)
    return sections


def section_body(text, title):
    section = next((item for item in find_h2_sections(text) if item["title"] == title), None)
    return text[section["body_start"]:section["end"]].strip() if section else ""


def parse_sections(text):
    sections = []
    for item in find_h2_sections(text):
        body = text[item["body_start"]:item["end"]].strip()
        sections.append({"title": item["title"], "body": body, "html": render_markdown(body)})
    return sections


def profile_title(text):
    match = re.search(r"^#\s+(.+)$", text, re.M)
    return match.group(1).strip() if match else "Untitled Profile"


def profile_description(text):
    without_title = re.sub(r"^#\s+.+\n?", "", text, count=1)
    intro = without_title.split("## ", 1)[0]
    lines = [line.strip() for line in intro.splitlines() if line.strip()]
    return lines[0] if lines else ""


def extract_json_section(text, title):
    body = section_body(text, title)
    if not body:
        raise ValueError(f"缺少 {title} 区块")
    match = re.search(r"```json\s*(.*?)```", body, re.S | re.I)
    data = json.loads(match.group(1) if match else body)
    if not isinstance(data, dict):
        raise ValueError(f"{title} 必须是 JSON 对象")
    return data


def json_section(data):
    return "```json\n" + json.dumps(data, ensure_ascii=False, indent=2) + "\n```"


def default_controls(format_key):
    controls = {
        "layout": "article", "density": "comfortable", "accent": "#667eea",
        "heading_style": "underlined", "show_metadata": True, "show_toc": False,
        "show_question": True, "show_intuition": True, "show_definition": True,
        "show_steps": True, "show_table": True, "show_callout": True,
        "show_faq": True, "show_glossary": True, "show_sources": True,
    }
    if format_key == "blog":
        controls.update({"show_faq": False, "show_glossary": False})
    elif format_key == "analysis":
        controls.update({
            "layout": "dashboard", "show_question": False, "show_intuition": False,
            "show_definition": False, "show_steps": False, "show_faq": False,
            "show_glossary": False,
        })
    elif format_key == "maintenance":
        controls.update({
            "layout": "maintenance", "density": "compact", "show_question": False,
            "show_intuition": False, "show_definition": False, "show_glossary": False,
            "show_toc": True,
        })
    elif format_key == "formal":
        controls.update({
            "layout": "paper", "show_question": False, "show_intuition": False,
            "show_definition": False, "show_steps": False, "show_callout": False,
            "show_faq": False, "show_glossary": False,
        })
    return controls


def default_sample(format_key, title="文档风格样例"):
    samples = {
        "md": {
            "title": title, "subtitle": "用最小样例展示结构、节奏与信息层级",
            "audience": "需要理解问题并复述因果链的读者", "updated": "2026-12-22",
            "question": "为什么结论看起来正确，实际过程却仍然说不通？",
            "observation": "先给出一个具体现象，让读者知道这份文档要解释什么。",
            "intuition": "先用一个日常类比建立直觉，再明确类比不适用的边界。",
            "definition": "随后给出精确定义，并说明它在完整链路中的作用。",
            "steps": ["复现问题并保留原始证据。", "沿着机制逐层排查。", "用验证结果闭环。"],
            "table": {
                "headers": ["维度", "判断问题", "样例结论"],
                "rows": [["现象", "发生了什么", "结果与预期不一致"], ["机制", "为什么会发生", "关键环节缺少约束"], ["证据", "如何证明", "报告、日志与代码互相印证"]],
            },
            "callout": "关键区别：平均值正确，不代表短时行为稳定。",
            "faq": [{"question": "换一个配置能解决吗？", "answer": "先确认它改变的是目标值，还是底层机制。"}],
            "glossary": [{"term": "因果链", "definition": "从现象逐层追溯到根因的说明路径。"}],
            "sources": ["测试报告与原始日志", "代码路径与配置定义"],
        },
        "html": {
            "title": title, "subtitle": "任务优先、可扫读、可验证的维测文档",
            "audience": "测试 / 软件 / 硬件工程师", "updated": "2026-12-22",
            "question": "如何安全复现、定位并验证问题？",
            "observation": "先确认适用范围、基线和前置材料。", "intuition": "",
            "definition": "每个操作都包含动作、期望结果和异常处理。",
            "steps": ["准备日志、版本与复现步骤。", "按顺序执行检查并记录实际结果。", "完成验证，必要时恢复基线并归档。"],
            "table": {
                "headers": ["检查项", "期望结果", "实际结果"],
                "rows": [["平均位速率", "#1 PASS", "待填写"], ["短时漂移", "#2 PASS", "待填写"]],
            },
            "callout": "修改配置前确认影响范围，不要写入未经验证的寄存器值。",
            "faq": [{"question": "验证失败怎么办？", "answer": "恢复原始配置，保留证据并升级给负责人。"}],
            "glossary": [], "sources": ["测试报告", "寄存器定义", "内核日志"],
        },
        "formal": {
            "title": title, "subtitle": "面向评审的结论、证据与行动建议",
            "audience": "项目评审人与技术负责人", "updated": "2026-12-22",
            "question": "平均准确，但短时不稳定",
            "observation": "测试表明平均位速率正确，但短时漂移超出限值。", "intuition": "",
            "definition": "当前软件路径不具备抖动调节能力，建议转入硬件时钟域排查。", "steps": [],
            "table": {"headers": ["维度", "结果"], "rows": [["平均频率", "正确"], ["短时稳定度", "不足"], ["软件修复点", "当前无"]]},
            "callout": "", "faq": [], "glossary": [],
            "sources": ["认证测试报告", "PMIC 驱动", "寄存器定义"],
        },
    }
    return deepcopy(samples[format_key])


def normalize_controls(value, format_key):
    controls = default_controls(format_key)
    if not isinstance(value, dict):
        return controls
    if value.get("layout") in {"article", "focused", "dashboard", "paper", "maintenance"}:
        controls["layout"] = value["layout"]
    if value.get("density") in {"compact", "comfortable", "spacious"}:
        controls["density"] = value["density"]
    if isinstance(value.get("accent"), str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value["accent"]):
        controls["accent"] = value["accent"]
    if value.get("heading_style") in {"plain", "underlined", "numbered"}:
        controls["heading_style"] = value["heading_style"]
    for key in BOOL_CONTROLS:
        if isinstance(value.get(key), bool):
            controls[key] = value[key]
    return controls


def text_value(value, fallback=""):
    return value.strip() if isinstance(value, str) else fallback


def list_value(value):
    return [item.strip() for item in value if isinstance(item, str) and item.strip()] if isinstance(value, list) else []


def normalize_sample(value, format_key, title):
    sample = default_sample(format_key, title)
    if not isinstance(value, dict):
        return sample
    for key in ("title", "subtitle", "audience", "updated", "question", "observation", "intuition", "definition", "callout"):
        sample[key] = text_value(value.get(key), sample[key])
    sample["steps"] = list_value(value.get("steps")) if "steps" in value else sample["steps"]
    sample["sources"] = list_value(value.get("sources")) if "sources" in value else sample["sources"]
    table = value.get("table")
    if isinstance(table, dict):
        headers = list_value(table.get("headers"))
        rows = []
        if isinstance(table.get("rows"), list):
            for row in table["rows"][:20]:
                if isinstance(row, list):
                    rows.append([text_value(cell) for cell in row[:12]])
        if headers and rows:
            sample["table"] = {"headers": headers[:12], "rows": rows}
    for key in ("faq", "glossary"):
        entries = []
        if isinstance(value.get(key), list):
            for item in value[key][:20]:
                if isinstance(item, dict):
                    first = text_value(item.get("question") or item.get("term"))
                    second = text_value(item.get("answer") or item.get("definition"))
                    if first and second:
                        entries.append({"question": first, "answer": second, "term": first, "definition": second})
        if key in value:
            sample[key] = entries
    return sample


def render_table(table):
    if not table.get("headers") or not table.get("rows"):
        return ""
    head = "".join(f"<th>{escape(cell)}</th>" for cell in table["headers"])
    rows = "".join("<tr>" + "".join(f"<td>{escape(cell)}</td>" for cell in row) + "</tr>" for row in table["rows"])
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'


def render_preview_html(sample, controls, theme, format_key):
    title = escape(sample["title"] or "文档风格样例")
    sections = []
    if controls["show_question"] and sample["question"]:
        sections.append(f'<section id="question"><h2>先看懂问题</h2><blockquote class="question">{escape(sample["question"])}</blockquote><p>{escape(sample["observation"])}</p></section>')
    if controls["show_intuition"] and sample["intuition"]:
        sections.append(f'<section id="intuition"><h2>先建立直觉</h2><p>{escape(sample["intuition"])}</p></section>')
    if controls["show_definition"] and sample["definition"]:
        sections.append(f'<section id="definition"><h2>概念与机制</h2><p>{escape(sample["definition"])}</p></section>')
    if controls["show_steps"] and sample["steps"]:
        steps = "".join(f"<li>{escape(item)}</li>" for item in sample["steps"])
        sections.append(f'<section id="steps"><h2>操作 / 推进步骤</h2><ol>{steps}</ol></section>')
    if controls["show_table"]:
        sections.append(f'<section id="comparison"><h2>关键对比</h2>{render_table(sample["table"])}</section>')
    if controls["show_callout"] and sample["callout"]:
        sections.append(f'<aside class="callout">{escape(sample["callout"])}</aside>')
    if controls["show_faq"] and sample["faq"]:
        items = "".join(f'<details><summary>{escape(item["question"])}</summary><p>{escape(item["answer"])}</p></details>' for item in sample["faq"])
        sections.append(f'<section id="faq"><h2>常见问题</h2>{items}</section>')
    if controls["show_glossary"] and sample["glossary"]:
        items = "".join(f'<div><dt>{escape(item["term"])}</dt><dd>{escape(item["definition"])}</dd></div>' for item in sample["glossary"])
        sections.append(f'<section id="glossary"><h2>术语表</h2><dl>{items}</dl></section>')
    if controls["show_sources"] and sample["sources"]:
        sources = "".join(f"<li>{escape(item)}</li>" for item in sample["sources"])
        sections.append(f'<section id="sources"><h2>数据来源</h2><ul>{sources}</ul></section>')
    if controls["heading_style"] == "numbered":
        sections = [item.replace("<h2>", f"<h2>{count}. ", 1) for count, item in enumerate(sections, 1)]
    toc = ""
    if controls["show_toc"] and sections:
        labels = re.findall(r"<h2>(.*?)</h2>", "".join(sections))
        toc = '<nav class="toc"><strong>本页目录</strong><ol>' + "".join(f"<li>{label}</li>" for label in labels) + "</ol></nav>"
    metadata = ""
    if controls["show_metadata"]:
        metadata = f'''<dl class="metadata">
          <div><dt>适用对象</dt><dd>{escape(sample["audience"])}</dd></div>
          <div><dt>权威格式</dt><dd>{escape(FORMATS[format_key])}</dd></div>
          <div><dt>更新日期</dt><dd>{escape(sample["updated"])}</dd></div>
        </dl>'''
    summary = ""
    if controls["layout"] in {"dashboard", "paper"}:
        summary = f'''<aside class="summary-card">
          <span class="kicker">Key message</span>
          <h2>{escape(sample["question"] or sample["title"])}</h2>
          <p>{escape(sample["observation"] or sample["definition"])}</p>
          <div class="summary-rule">规则驱动 · {escape(controls["density"])} · {escape(controls["heading_style"])}</div>
        </aside>'''
    return f'''<!doctype html>
<html lang="zh-CN" data-theme="{theme}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{PREVIEW_CSS}</style>
</head>
<body data-layout="{controls['layout']}" data-density="{controls['density']}" data-heading="{controls['heading_style']}" style="--doc-accent:{controls['accent']}">
  <div class="doc-layout">
    <article class="document">
      <header class="document-header">
        <div class="kicker">Doc Studio · {escape(FORMATS[format_key])}</div>
        <h1>{title}</h1>
        <p class="subtitle">{escape(sample["subtitle"])}</p>
      </header>
      {metadata}
      {toc}
      {''.join(sections)}
      <footer>由本地规则与样例实时生成 · Doc Studio</footer>
    </article>
    {summary}
  </div>
</body>
</html>'''


def preview_payload(raw, format_key):
    warnings = []
    try:
        controls = normalize_controls(extract_json_section(raw, "预览控制"), format_key)
    except (ValueError, json.JSONDecodeError) as exc:
        controls = default_controls(format_key)
        warnings.append(f"预览控制使用默认值：{exc}")
    try:
        sample = normalize_sample(extract_json_section(raw, "样例文本"), format_key, profile_title(raw))
    except (ValueError, json.JSONDecodeError) as exc:
        sample = default_sample(format_key, profile_title(raw))
        warnings.append(f"样例文本使用默认值：{exc}")
    return {
        "controls": controls, "sample": sample, "warnings": warnings,
        "previews": {theme: render_preview_html(sample, controls, theme, format_key) for theme in ("dark", "light")},
    }


def profile_path(filename):
    path = (REFERENCES_DIR / filename).resolve()
    if path.parent != REFERENCES_DIR.resolve() or path.suffix != ".md" or not re.fullmatch(r"[a-z0-9][a-z0-9-]*\.md", filename):
        raise StudioError("invalid profile path")
    return path


def category_for_profile(filename, catalog=None):
    catalog = catalog or load_catalog()
    return next((item for item in catalog["categories"] if filename in item["profiles"]), None)


def profile_payload(filename, category):
    path = profile_path(filename)
    text = path.read_text(encoding="utf-8")
    preview = preview_payload(text, category["format_key"])
    return {
        "file": filename, "title": profile_title(text), "description": profile_description(text),
        "raw": text, "sections": parse_sections(text), "controls": preview["controls"],
        "warnings": preview["warnings"], "previews": preview["previews"],
        "format": category["format"], "format_key": category["format_key"],
    }


def build_catalog():
    with STATE_LOCK:
        catalog = load_catalog()
        for category in catalog["categories"]:
            category["profiles"] = [profile_payload(name, category) for name in category["profiles"]]
        return {"token": TOKEN, "categories": catalog["categories"]}


def replace_section(text, section_title, content):
    section = next((item for item in find_h2_sections(text) if item["title"] == section_title), None)
    if section is None:
        raise StudioError("section not found")
    replacement = f"\n{content.strip()}\n\n"
    return text[:section["body_start"]] + replacement + text[section["end"]:]


def append_section(text, title, content):
    section = next((item for item in find_h2_sections(text) if item["title"] == title), None)
    if section:
        body = text[section["body_start"]:section["end"]].rstrip()
        return text[:section["body_start"]] + "\n" + body + "\n" + content.strip() + "\n\n"
    return text.rstrip() + f"\n\n## {title}\n\n{content.strip()}\n"


def move_to_trash(path):
    TRASH_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(3)
    target = TRASH_DIR / stamp / path.name
    target.parent.mkdir()
    shutil.move(str(path), str(target))
    return target


def clean_text(value, name, limit):
    if not isinstance(value, str) or not value.strip():
        raise StudioError(f"{name} is required")
    value = value.strip()
    if len(value) > limit:
        raise StudioError(f"{name} is too long")
    return value


def next_category_id(catalog):
    index = len(catalog["categories"]) + 1
    existing = {item["id"] for item in catalog["categories"]}
    while f"category-{index}" in existing:
        index += 1
    return f"category-{index}"


def next_profile_filename(category, catalog):
    index = 1
    existing = {name for item in catalog["categories"] for name in item["profiles"]}
    while True:
        filename = f"style-{category['id']}-{index:03d}.md"
        if filename not in existing and not (REFERENCES_DIR / filename).exists():
            return filename
        index += 1


def profile_template(title, description, format_key):
    controls = default_controls(format_key)
    sample = default_sample(format_key, title)
    return f'''# {title}

{description}

## Purpose

Define the document goal, intended reader, and authoritative format for this style profile.

## Required Structure

State the opening, main sections, evidence expectations, and closing sections required for this category.

## Style Rules

- Use precise language and a consistent information hierarchy.
- Keep the structure readable without decorative noise.
- Apply the category quality gate before delivery.

## 预览控制

{json_section(controls)}

## 样例文本

{json_section(sample)}

## Confirmed Rules

- [{datetime.now().strftime('%Y-%m-%d')}] Profile created in Doc Studio.
'''


def analyze_document(text, focus):
    text = text.strip()
    if not text:
        raise StudioError("document is empty")
    if len(text) > MAX_BODY:
        raise StudioError("document is too large", 413)
    visible = visible_text(text)
    headings = [match.group(1).strip() for match in re.finditer(r"^#{1,6}\s+(.+)$", text, re.M)]
    if not headings:
        headings = [re.sub(r"<[^>]+>", "", item).strip() for item in re.findall(r"<h[1-6][^>]*>(.*?)</h[1-6]>", text, re.I | re.S)]
    lowered_headings = " ".join(headings).lower()
    opening = visible[:1800]
    focus_terms = re.findall(r"[\u4e00-\u9fff]{2,}|[a-zA-Z][a-zA-Z0-9_-]{1,}", (focus or "").lower())
    candidates = []

    def evidence_for(keywords):
        lowered = visible.lower()
        for keyword in keywords:
            position = lowered.find(keyword.lower())
            if position >= 0:
                return re.sub(r"\s+", " ", visible[max(0, position - 70):min(len(visible), position + 150)]).strip()
        return re.sub(r"\s+", " ", visible[:180]).strip()

    def add(title, rule, keywords):
        evidence = evidence_for(keywords)
        haystack = f"{title} {rule} {evidence}".lower()
        candidates.append({
            "id": f"candidate-{len(candidates) + 1}", "title": title, "rule": rule,
            "evidence": evidence, "focus_match": any(term in haystack for term in focus_terms),
        })

    if re.search(r"读者|受众|适用对象|目标 audience|audience", opening, re.I):
        add("开头声明读者与目标", "在开头用简短元信息声明读者/受众、目标、适用范围和日期，让读者先判断是否适用。", ["读者", "受众", "适用对象", "目标"])
    if re.search(r"[?？]", opening) or re.search(r"为什么|如何|怎么", lowered_headings[:160]):
        add("问题驱动开场", "从一个具体问题或反直觉现象开场，再明确读者将获得什么解释。", ["为什么", "如何", "？", "?"])
    if re.search(r"结论|摘要|概要|决策", " ".join(headings[:3]), re.I):
        add("结论或摘要前置", "把结论、决策或执行摘要放在前三个章节内，并同时说明置信度和实际影响。", ["结论", "摘要", "概要", "决策"])
    if re.search(r"现象|问题|背景", lowered_headings) and re.search(r"概念|原理|机制", lowered_headings) and re.search(r"证据|验证|来源", lowered_headings):
        add("渐进式因果链", "沿用“现象 → 概念 → 机制 → 证据”的章节顺序，先建立直觉，再给精确定义，最后回到证据。", ["现象", "概念", "机制", "证据"])
    if re.search(r"直觉|类比|想象|通俗", visible) and re.search(r"定义|概念|严格", visible):
        add("直觉先于定义", "重要概念先给直觉或类比，再给精确定义，并明确类比停止生效的边界。", ["直觉", "类比", "定义"])
    if re.search(r"因果|链路|机制|→|->", visible):
        add("显式机制链路", "用因果链或机制图连接现象、配置、代码行为与根因，避免只重复结论。", ["因果", "链路", "机制", "→"])
    if re.search(r"^\s*\|.+\|\s*$", text, re.M) or re.search(r"<table\b", text, re.I):
        add("对比表承载易混信息", "对易混概念、方案或结果使用对比表，表头明确维度，单元格保持简短。", ["对比", "|", "<table"])
    if re.search(r"FAQ|常见问题|疑问", text, re.I):
        add("结尾回答真实疑问", "在正文后设置 FAQ，只保留目标读者接下来最可能提出的问题。", ["FAQ", "常见问题", "疑问"])
    if re.search(r"术语表|术语与来源|glossary", text, re.I):
        add("集中解释术语", "引入较多术语时增加术语表，并区分直接证据与解释性背景。", ["术语表", "术语", "glossary"])
    if re.search(r"数据来源|参考资料|来源|证据链", text):
        add("来源可追溯", "为关键结论标注来源，区分测量事实、代码证据、推断和缺失信息。", ["来源", "参考", "证据链"])
    if re.search(r"不确定性|假设|推断|待确认|缺失", visible):
        add("显式标注不确定性", "把假设、推断、待确认项与已证实事实分开写，避免确定性措辞掩盖证据缺口。", ["不确定性", "假设", "推断", "待确认"])
    if re.search(r"负责人|行动项|截止|下一步", visible):
        add("行动项可执行", "行动项包含负责人、时间和验证方式；会议记录聚焦决策与行动而非逐字记录。", ["负责人", "行动项", "下一步"])
    if re.search(r"风险|注意事项|回滚|验证结果", visible):
        add("维测文档闭环", "维测文档分别突出风险、操作步骤、验证结果与回滚路径，每步给出期望结果。", ["风险", "注意事项", "回滚", "验证结果"])
    if re.search(r"```[a-zA-Z0-9_+-]+", text):
        add("代码块标注语言", "所有代码块标注语言，示例应可执行或明确说明运行前提。", ["```"])
    if not candidates:
        add("保留清晰标题层级", "保持单一 H1 和稳定的 H2/H3 层级，让章节顺序与文档目标一致。", headings[:1] or ["标题"])
    candidates.sort(key=lambda item: not item["focus_match"])
    return {
        "summary": {
            "headings": len(headings),
            "tables": len(re.findall(r"^\s*\|.+\|\s*$", text, re.M)) + len(re.findall(r"<table\b", text, re.I)),
            "code_blocks": len(re.findall(r"```", text)) // 2,
            "characters": len(visible), "reading_minutes": max(1, round(len(visible) / 500)),
            "heading_preview": headings[:12],
        },
        "focus_terms": focus_terms, "candidates": candidates[:14],
        "note": "本地结构分析，不调用外部模型；焦点用于排序，确认后才会写入规则。",
    }


def append_learning_rules(text, source_name, rules):
    source_name = re.sub(r"[`\r\n]", " ", source_name)[:120]
    date = datetime.now().strftime("%Y-%m-%d")
    lines = [f"- [{date}] 从 `{source_name}` 确认：{rule}" for rule in rules]
    return append_section(text, "学习规则", "\n".join(lines))


class StudioHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STUDIO_DIR), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def require_token(self):
        if self.headers.get("X-Studio-Token") != TOKEN:
            self.send_json({"error": "invalid or missing studio token"}, 403)
            return False
        return True

    def read_payload(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise StudioError("invalid content length")
        if length <= 0 or length > MAX_BODY:
            raise StudioError("invalid request size", 413)
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise StudioError("invalid JSON body") from exc
        if not isinstance(payload, dict):
            raise StudioError("JSON body must be an object")
        return payload

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/catalog":
            self.send_json(build_catalog())
            return
        if path == "/":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self):
        if not self.require_token():
            return
        try:
            path = urlparse(self.path).path
            payload = self.read_payload()
            with STATE_LOCK:
                if path == "/api/preview":
                    raw = clean_text(payload.get("raw"), "raw", MAX_BODY)
                    format_key = payload.get("format_key", "md")
                    if format_key not in FORMATS:
                        raise StudioError("invalid format")
                    self.send_json(preview_payload(raw, format_key))
                    return
                if path == "/api/open":
                    self.open_target(payload)
                    return
                if path == "/api/import/analyze":
                    self.send_json(analyze_document(clean_text(payload.get("text"), "text", MAX_BODY), text_value(payload.get("focus"))))
                    return
                if path == "/api/import/apply":
                    self.apply_import(payload)
                    return
                if path == "/api/category":
                    self.create_category(payload)
                    return
                match = re.fullmatch(r"/api/category/([a-z0-9-]+)/profile", path)
                if match:
                    self.create_profile(match.group(1), payload)
                    return
                match = re.fullmatch(r"/api/profile/([a-z0-9-]+\.md)/section", path)
                if match:
                    self.update_section(match.group(1), payload)
                    return
                raise StudioError("not found", 404)
        except StudioError as exc:
            self.send_json({"error": str(exc)}, exc.status)
        except OSError as exc:
            self.send_json({"error": "file operation failed: " + str(exc)}, 500)

    def do_PATCH(self):
        if not self.require_token():
            return
        try:
            path = urlparse(self.path).path
            payload = self.read_payload()
            with STATE_LOCK:
                match = re.fullmatch(r"/api/category/([a-z0-9-]+)", path)
                if match:
                    self.update_category(match.group(1), payload)
                    return
                match = re.fullmatch(r"/api/profile/([a-z0-9-]+\.md)", path)
                if match:
                    self.update_profile(match.group(1), payload)
                    return
                raise StudioError("not found", 404)
        except StudioError as exc:
            self.send_json({"error": str(exc)}, exc.status)
        except OSError as exc:
            self.send_json({"error": "file operation failed: " + str(exc)}, 500)

    def do_DELETE(self):
        if not self.require_token():
            return
        try:
            path = urlparse(self.path).path
            payload = self.read_payload()
            with STATE_LOCK:
                match = re.fullmatch(r"/api/category/([a-z0-9-]+)", path)
                if match:
                    self.delete_category(match.group(1), payload)
                    return
                match = re.fullmatch(r"/api/profile/([a-z0-9-]+\.md)", path)
                if match:
                    self.delete_profile(match.group(1), payload)
                    return
                raise StudioError("not found", 404)
        except StudioError as exc:
            self.send_json({"error": str(exc)}, exc.status)
        except OSError as exc:
            self.send_json({"error": "file operation failed: " + str(exc)}, 500)

    def update_section(self, filename, payload):
        path = profile_path(filename)
        catalog = load_catalog()
        category = category_for_profile(filename, catalog)
        if not category:
            raise StudioError("profile is not editable")
        section = clean_text(payload.get("section"), "section", 120)
        content = payload.get("content")
        if not isinstance(content, str):
            raise StudioError("content must be a string")
        if section in {"预览控制", "样例文本"}:
            try:
                extract_json_section(f"## {section}\n\n{content}", section)
            except (ValueError, json.JSONDecodeError) as exc:
                raise StudioError(str(exc)) from exc
        updated = replace_section(path.read_text(encoding="utf-8"), section, content)
        atomic_write(path, updated)
        self.send_json({"ok": True, "profile": profile_payload(filename, category)})

    def create_category(self, payload):
        catalog = load_catalog()
        name = clean_text(payload.get("name"), "name", 80)
        description = clean_text(payload.get("description"), "description", 500)
        format_key = payload.get("format_key", "md")
        if format_key not in FORMATS:
            raise StudioError("invalid format")
        category = {
            "id": next_category_id(catalog), "name": name, "short": name[:8],
            "format": FORMATS[format_key], "format_key": format_key,
            "description": description, "profiles": [],
        }
        catalog["categories"].append(category)
        write_catalog(catalog)
        self.send_json({"ok": True, "category": category}, 201)

    def update_category(self, category_id, payload):
        catalog = load_catalog()
        category = next((item for item in catalog["categories"] if item["id"] == category_id), None)
        if not category:
            raise StudioError("category not found", 404)
        category["name"] = clean_text(payload.get("name"), "name", 80)
        category["short"] = category["name"][:8]
        category["description"] = clean_text(payload.get("description"), "description", 500)
        format_key = payload.get("format_key", category["format_key"])
        if format_key not in FORMATS:
            raise StudioError("invalid format")
        category["format_key"] = format_key
        category["format"] = FORMATS[format_key]
        write_catalog(catalog)
        self.send_json({"ok": True, "category": category})

    def delete_category(self, category_id, payload):
        catalog = load_catalog()
        category = next((item for item in catalog["categories"] if item["id"] == category_id), None)
        if not category:
            raise StudioError("category not found", 404)
        if payload.get("confirm") != category["name"]:
            raise StudioError("confirmation does not match category name")
        files = [name for name in category["profiles"] if sum(name in item["profiles"] for item in catalog["categories"]) == 1]
        catalog["categories"].remove(category)
        write_catalog(catalog)
        try:
            for filename in files:
                move_to_trash(profile_path(filename))
        except OSError:
            catalog["categories"].append(category)
            write_catalog(catalog)
            raise
        self.send_json({"ok": True})

    def create_profile(self, category_id, payload):
        catalog = load_catalog()
        category = next((item for item in catalog["categories"] if item["id"] == category_id), None)
        if not category:
            raise StudioError("category not found", 404)
        title = clean_text(payload.get("title"), "title", 120).replace("\n", " ")
        description = clean_text(payload.get("description"), "description", 500).replace("\n", " ")
        filename = payload.get("filename") or next_profile_filename(category, catalog)
        profile_path(filename)
        if (REFERENCES_DIR / filename).exists() or any(filename in item["profiles"] for item in catalog["categories"]):
            raise StudioError("profile filename already exists")
        path = REFERENCES_DIR / filename
        atomic_write(path, profile_template(title, description, category["format_key"]))
        category["profiles"].append(filename)
        try:
            write_catalog(catalog)
        except OSError:
            path.unlink(missing_ok=True)
            raise
        self.send_json({"ok": True, "profile": profile_payload(filename, category)}, 201)

    def update_profile(self, filename, payload):
        path = profile_path(filename)
        catalog = load_catalog()
        category = category_for_profile(filename, catalog)
        if not category:
            raise StudioError("profile not found", 404)
        old_text = path.read_text(encoding="utf-8")
        title = clean_text(payload.get("title"), "title", 120).replace("\n", " ")
        description = clean_text(payload.get("description"), "description", 500).replace("\n", " ")
        new_filename = payload.get("filename") or filename
        new_path = profile_path(new_filename)
        if new_filename != filename and (new_path.exists() or any(new_filename in item["profiles"] for item in catalog["categories"])):
            raise StudioError("profile filename already exists")
        updated = re.sub(r"^#\s+.+$", f"# {title}", old_text, count=1, flags=re.M)
        old_description = profile_description(updated)
        if old_description:
            updated = updated.replace(old_description, description, 1)
        else:
            updated = updated.replace(f"# {title}\n", f"# {title}\n\n{description}\n", 1)
        if new_filename != filename:
            os.replace(path, new_path)
        atomic_write(new_path, updated)
        category["profiles"] = [new_filename if name == filename else name for name in category["profiles"]]
        try:
            write_catalog(catalog)
        except OSError:
            atomic_write(new_path, old_text)
            if new_filename != filename:
                os.replace(new_path, path)
            raise
        self.send_json({"ok": True, "profile": profile_payload(new_filename, category), "old_file": filename})

    def delete_profile(self, filename, payload):
        path = profile_path(filename)
        catalog = load_catalog()
        category = category_for_profile(filename, catalog)
        if not category:
            raise StudioError("profile not found", 404)
        title = profile_title(path.read_text(encoding="utf-8"))
        if payload.get("confirm") != title:
            raise StudioError("confirmation does not match profile name")
        shared = sum(filename in item["profiles"] for item in catalog["categories"]) > 1
        category["profiles"].remove(filename)
        write_catalog(catalog)
        moved = None
        if not shared:
            try:
                moved = move_to_trash(path)
            except OSError:
                category["profiles"].append(filename)
                write_catalog(catalog)
                raise
        self.send_json({"ok": True, "moved": str(moved) if moved else None})

    def open_target(self, payload):
        target = payload.get("target")
        if target == "profile":
            path = profile_path(payload.get("file"))
            webbrowser.open(path.resolve().as_uri())
        elif target == "folder":
            path = REFERENCES_DIR if payload.get("folder") == "references" else STUDIO_DIR
            if os.name == "nt":
                os.startfile(str(path))
            else:
                webbrowser.open(path.resolve().as_uri())
        else:
            raise StudioError("invalid open target")
        self.send_json({"ok": True})

    def apply_import(self, payload):
        catalog = load_catalog()
        category = next((item for item in catalog["categories"] if item["id"] == payload.get("category_id")), None)
        if not category:
            raise StudioError("category not found", 404)
        filename = payload.get("profile_file")
        if filename not in category["profiles"]:
            raise StudioError("profile not found", 404)
        rules = payload.get("rules")
        if not isinstance(rules, list) or not rules:
            raise StudioError("select at least one rule")
        clean_rules = [re.sub(r"[\r\n]+", " ", rule.strip())[:1000] for rule in rules if isinstance(rule, str) and rule.strip()]
        if not clean_rules or len(clean_rules) > 30:
            raise StudioError("invalid rule count")
        path = profile_path(filename)
        updated = append_learning_rules(path.read_text(encoding="utf-8"), text_value(payload.get("source_name"), "imported document"), clean_rules)
        atomic_write(path, updated)
        self.send_json({"ok": True, "count": len(clean_rules), "profile": profile_payload(filename, category)})

    def log_message(self, fmt, *args):
        print("[doc-studio] " + (fmt % args))


def main():
    parser = argparse.ArgumentParser(description="Start the local Doc Studio rule manager.")
    parser.add_argument("--port", type=int, default=0, help="Port to bind; 0 chooses a free port.")
    parser.add_argument("--no-browser", action="store_true", help="Do not open the default browser.")
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), StudioHandler)
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"Doc Studio: {url}")
    print("Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
