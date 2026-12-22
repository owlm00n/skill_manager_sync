#!/usr/bin/env python3
import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

TYPES = {
    "tutorial", "study-notes", "blog", "note", "analysis", "postmortem",
    "report", "plan", "meeting", "decision", "status", "runbook",
    "maintenance", "troubleshooting", "reference", "api", "deliverable",
}
FORMATS = {"md", "html", "docx", "pdf", "pptx"}
NAME_RE = re.compile(
    r"^(?P<id>[a-z0-9][a-z0-9._-]*)_"
    r"(?P<type>tutorial|study-notes|blog|note|analysis|postmortem|report|plan|meeting|decision|status|runbook|maintenance|troubleshooting|reference|api|deliverable)_"
    r"(?P<topic>[a-z0-9]+(?:-[a-z0-9]+)*)__"
    r"(?P<date>\d{8})\.(?P<ext>md|html|docx|pdf|pptx)$"
)
PLACEHOLDERS = ("TODO", "TBD", "<placeholder>", "\u5f85\u8865\u5145")


def read_text(path):
    return path.read_text(encoding="utf-8", errors="replace")


def validate(path, expected_type=None, expected_format=None):
    checks = []
    errors = []
    warnings = []

    def check(name, ok, message=""):
        entry = {"name": name, "ok": bool(ok)}
        if not ok:
            entry["message"] = message or name
            errors.append(message or name)
        checks.append(entry)

    exists = path.exists()
    check("exists", exists, "file does not exist")
    if not exists:
        return {"ok": False, "path": str(path), "checks": checks, "errors": errors, "warnings": warnings}

    is_file = path.is_file()
    check("is_file", is_file, "path is not a file")
    if not is_file:
        return {"ok": False, "path": str(path), "checks": checks, "errors": errors, "warnings": warnings}

    size = path.stat().st_size
    check("non_empty", size > 0, "file is empty")

    match = NAME_RE.match(path.name)
    check("filename", bool(match), "filename does not match {id}_{type}_{topic}__{YYYYMMDD}.{ext}")
    if match:
        if expected_type and match.group("type") != expected_type:
            check("type_consistency", False, "filename type does not match --type")
        else:
            check("type_consistency", True)
        if expected_format and match.group("ext") != expected_format:
            check("format_consistency", False, "filename extension does not match --format")
        else:
            check("format_consistency", True)
    else:
        check("type_consistency", False, "cannot validate type because filename is invalid")
        check("format_consistency", False, "cannot validate format because filename is invalid")

    ext = path.suffix.lower().lstrip(".")
    if ext in {"md", "html"}:
        text = read_text(path)
        found = [marker for marker in PLACEHOLDERS if marker in text]
        check("no_placeholders", not found, "placeholder markers found: " + ", ".join(found) if found else "")
        if ext == "md":
            check("markdown_h1", bool(re.search(r"(?m)^#\s+\S", text)), "Markdown H1 heading is missing")
        else:
            lowered = text.lower()
            check("html_structure", "<html" in lowered and "</html>" in lowered, "HTML document structure is incomplete")
            check("html_title", bool(re.search(r"<title[^>]*>\s*\S", text, re.I)), "HTML title is missing")
            check("html_lang", bool(re.search(r"<html[^>]*\blang\s*=", text, re.I)), "HTML lang attribute is missing")
            check("html_h1", bool(re.search(r"<h1(?:\s|>)", text, re.I)), "HTML H1 heading is missing")
    elif ext in {"docx", "pptx"}:
        is_zip = zipfile.is_zipfile(path)
        check("office_zip", is_zip, "Office file is not a valid ZIP container")
        if is_zip:
            required = "word/document.xml" if ext == "docx" else "ppt/presentation.xml"
            with zipfile.ZipFile(path) as archive:
                names = set(archive.namelist())
            check("office_main_part", required in names, "Office main part is missing: " + required)
    elif ext == "pdf":
        with path.open("rb") as handle:
            signature = handle.read(5)
        check("pdf_signature", signature == b"%PDF-", "PDF signature is missing")

    return {"ok": not errors, "path": str(path), "checks": checks, "errors": errors, "warnings": warnings}


def main():
    parser = argparse.ArgumentParser(description="Validate a Doc Studio document filename and basic structure.")
    parser.add_argument("path", help="Document path")
    parser.add_argument("--type", choices=sorted(TYPES), help="Expected document type")
    parser.add_argument("--format", choices=sorted(FORMATS), help="Expected authoritative format")
    args = parser.parse_args()
    result = validate(Path(args.path), args.type, args.format)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
