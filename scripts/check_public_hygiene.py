#!/usr/bin/env python3
"""Guard the public CWOS package against private Obsidian vault, path, or PII leakage."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

TEXT_SUFFIXES = {".md", ".yaml", ".yml", ".json", ".jsonl", ".py", ".mjs", ".js", ".txt"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "dist"}

# Strip inline code and fenced code blocks where literal syntax examples like `[[...]]` may appear
INLINE_CODE = re.compile(r"`+[^`\n]*`+")

HYGIENE_RULES = (
    (re.compile(r"\[\[[^\]\n]+\]\]"), "Obsidian wikilink found outside code span"),
    (re.compile(r"[A-Za-z]:\\Users\\[^\s\"'`]+"), "Windows local user absolute path"),
    (re.compile(r"(?<!\w)/(?:Users|home)/[A-Za-z0-9._-]+/"), "POSIX local user absolute path"),
    (re.compile(r"https?://(?:www\.)?notion\.so/[A-Za-z0-9_-]{12,}"), "Private Notion page link"),
    (re.compile(r"知识库\s*wiki/|规则\s*schema/"), "Private Obsidian vault internal folder path"),
    (re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"), "Suspected personal Chinese mobile phone number"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@(?!example\.com\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "Personal or organizational email address"),
)


def scan_text(text: str, rel_path: str) -> list[str]:
    findings: list[str] = []
    for line_no, raw_line in enumerate(text.splitlines(), 1):
        # Only this literal placeholder is exempt; code blocks and inline code are scanned.
        searchable = raw_line.replace("[[...]]", "")
        for pattern, label in HYGIENE_RULES:
            match = pattern.search(searchable)
            if match:
                findings.append(f"{rel_path}:{line_no}: {label}: {match.group(0)}")
    return findings


def scan_package(root: Path) -> tuple[list[str], int]:
    findings: list[str] = []
    scanned = 0
    self_path = Path(__file__).resolve()
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        if path.resolve() == self_path:
            continue
        scanned += 1
        rel = path.relative_to(root).as_posix()
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as exc:
            findings.append(f"{rel}: cannot decode UTF-8: {exc}")
            continue
        findings.extend(scan_text(text, rel))
    return findings, scanned


def self_test() -> int:
    clean = "# 公开技法\n\n不要在公开仓放 `[[...]]` 这样的链接，也不要抄私人案例。\n"
    assert scan_text(clean, "clean.md") == []

    dirty = (
        "见 [[私人笔记/案例1]]。\n"
        "路径 C:\\Users\\Alice\\Obsidian\\vault\n"
        "来源 https://www.notion.so/abcdef1234567890\n"
        "联系 alice@company.cn 或 13812345678。\n"
    )
    assert scan_text("```\nC:\\Users\\Alice\\secret\n```", "fenced.md")
    assert scan_text("`[[私人笔记]]`", "inline.md")
    hits = scan_text(dirty, "dirty.md")
    assert len(hits) == 5, f"Expected 5 hygiene hits, got {hits}"
    print("PASS: check_public_hygiene self-test")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    root = args.root.resolve()
    findings, scanned = scan_package(root)
    print(f"INFO: scanned {scanned} text file(s) for public hygiene")
    if findings:
        for item in findings:
            print(f"ERROR: {item}", file=sys.stderr)
        print(f"FAIL: {len(findings)} public hygiene violation(s)", file=sys.stderr)
        return 1
    print("PASS: public package is clean (0 private/PII leakage findings)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
