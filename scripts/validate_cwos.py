#!/usr/bin/env python3
"""Validate CWOS v3.0 package structure, cross-agent assets, and static integrity."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


SKILL_NAME = "cwos-writing-system"
CORE_REFERENCES = [
    "01_系统启动与任务路由.md",
    "02_中文写作思维总纲.md",
    "03_材料分析与立意方法.md",
    "04_篇章结构与行文逻辑.md",
    "05_中文语言与文笔技法.md",
    "06_角色关系与写作情境.md",
    "07_文体任务分类手册.md",
    "08_写作执行工作流.md",
    "09_审稿与修改方法.md",
    "10_中文写作评价量表.md",
    "11_正反案例与修改示范.md",
    "12_模型能力测试题.md",
    "13_去AI味与活人感手术手册.md",
    "14_中文大师风范基因库.md",
    "15_多模型中文调校指南.md",
    "16_知识库养料蒸馏与脱敏协议.md",
]
REQUIRED_FILES = [
    "SKILL.md",
    "README.md",
    "package.json",
    "bin/install.mjs",
    "agents/openai.yaml",
    "codex/AGENTS.md",
    "claude/CLAUDE.md",
    "workbuddy/SKILL_GUIDE.md",
    "tests/test_cases.jsonl",
    "scripts/validate_cwos.py",
    "scripts/lint_draft.py",
    "scripts/eval_check.py",
    "scripts/check_public_hygiene.py",
    "references/Obsidian中文写作知识库接入.md",
    "references/VERSION.md",
]
BAD_REFERENCE_PATTERNS = [
    (re.compile(r"\bRULE-\d{3}\b"), "undefined RULE-* identifier"),
    (re.compile(r"\bS0[1-9](?:—|-)S10\b"), "unavailable S01—S10 source range"),
]
BAD_ESCAPE = re.compile(r"\\#|\\-|\\\*\\\*|\d+\\\.")
INLINE_CODE = re.compile(r"`+[^`\n]*`+")
ANTIGRAVITY_BODY_MAX_BYTES = 24_000
ANTIGRAVITY_FILE_MAX_BYTES = 46_080
ANTIGRAVITY_FILE_MAX_LINES = 800
EXPECTED_CASE_COUNT = 45


def add_error(errors: list[str], message: str) -> None:
    errors.append(message)


def parse_frontmatter(text: str, errors: list[str]) -> dict[str, str]:
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.DOTALL)
    if not match:
        add_error(errors, "SKILL.md has no valid YAML frontmatter block")
        return {}
    data: dict[str, str] = {}
    for raw_line in match.group(1).splitlines():
        if not raw_line.strip():
            continue
        if ":" not in raw_line:
            add_error(errors, f"Invalid frontmatter line: {raw_line!r}")
            continue
        key, value = raw_line.split(":", 1)
        data[key.strip()] = value.strip().strip('"').strip("'")
    return data


def validate_jsonl(path: Path, errors: list[str]) -> int:
    count = 0
    seen_ids: set[str] = set()
    ordered_ids: list[str] = []
    required_keys = {"id", "domain", "task", "expected_points", "forbidden", "dimensions"}
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = raw_line.strip()
        if not line:
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            add_error(errors, f"tests/test_cases.jsonl line {line_number}: {exc}")
            continue
        if not isinstance(value, dict):
            add_error(errors, f"tests/test_cases.jsonl line {line_number} is not a JSON object")
            continue
        missing_keys = required_keys - set(value)
        if missing_keys:
            add_error(
                errors,
                f"tests/test_cases.jsonl line {line_number}: missing keys {', '.join(sorted(missing_keys))}",
            )
        case_id = value.get("id")
        if case_id and case_id in seen_ids:
            add_error(errors, f"tests/test_cases.jsonl line {line_number}: duplicate id {case_id}")
        if case_id:
            seen_ids.add(case_id)
            ordered_ids.append(case_id)
        count += 1
    expected_ids = [f"CWOS-T{number:02d}" for number in range(1, EXPECTED_CASE_COUNT + 1)]
    if count != len(expected_ids):
        add_error(errors, f"Expected {EXPECTED_CASE_COUNT} regression cases, found {count}")
    if ordered_ids != expected_ids:
        add_error(
            errors,
            f"Regression case IDs must appear once in order from CWOS-T01 through CWOS-T{EXPECTED_CASE_COUNT:02d}",
        )
    return count


def markdown_outside_code(text: str) -> list[tuple[int, str]]:
    findings: list[tuple[int, str]] = []
    fence_char: str | None = None
    fence_size = 0
    for line_number, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip()
        fence = re.match(r"(`{3,}|~{3,})", stripped)
        if fence:
            marker = fence.group(1)
            char, size = marker[0], len(marker)
            if fence_char is None:
                fence_char, fence_size = char, size
            elif char == fence_char and size >= fence_size:
                fence_char, fence_size = None, 0
            continue
        if fence_char is not None:
            continue
        searchable = INLINE_CODE.sub("", line)
        match = BAD_ESCAPE.search(searchable)
        if match:
            findings.append((line_number, match.group(0)))
    return findings


def validate(root: Path, strict_dirname: bool) -> tuple[list[str], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    notices: list[str] = []

    valid_name = root.name == SKILL_NAME or root.name.startswith(SKILL_NAME + "-")
    if strict_dirname:
        valid_name = root.name == SKILL_NAME
    if not valid_name:
        expectation = SKILL_NAME if strict_dirname else f"{SKILL_NAME!r} or '{SKILL_NAME}-*'"
        add_error(errors, f"Skill directory must be named {expectation}; found {root.name!r}")

    for relative in REQUIRED_FILES:
        if not (root / relative).is_file():
            add_error(errors, f"Missing required file: {relative}")

    refs_dir = root / "references"
    for filename in CORE_REFERENCES:
        path = refs_dir / filename
        if not path.is_file():
            add_error(errors, f"Missing reference: references/{filename}")
        elif path.stat().st_size == 0:
            add_error(errors, f"Reference is empty: references/{filename}")

    pkg_path = root / "package.json"
    if pkg_path.is_file():
        try:
            pkg = json.loads(pkg_path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as exc:
            add_error(errors, f"package.json is invalid JSON: {exc}")
        else:
            if pkg.get("name") != SKILL_NAME:
                add_error(errors, f"package.json name must be {SKILL_NAME!r}")
            bin_map = pkg.get("bin", {})
            if not isinstance(bin_map, dict) or not bin_map:
                add_error(errors, "package.json must expose a bin installer for npx")
            else:
                for bin_name, rel_bin in bin_map.items():
                    if not (root / rel_bin).is_file():
                        add_error(errors, f"package.json bin {bin_name!r} target missing: {rel_bin}")

    skill_path = root / "SKILL.md"
    if skill_path.is_file():
        text = skill_path.read_text(encoding="utf-8-sig")
        frontmatter = parse_frontmatter(text, errors)
        frontmatter_match = re.match(r"^---\r?\n.*?\r?\n---\r?\n", text, re.DOTALL)
        unexpected = sorted(set(frontmatter) - {"name", "description"})
        if unexpected:
            add_error(errors, "Unexpected frontmatter keys: " + ", ".join(unexpected))
        if frontmatter.get("name") != SKILL_NAME:
            add_error(errors, f"Frontmatter name must be {SKILL_NAME!r}")
        description = frontmatter.get("description", "")
        if not description:
            add_error(errors, "Frontmatter description is missing")
        elif len(description) > 1024:
            add_error(errors, f"Frontmatter description exceeds 1024 characters: {len(description)}")
        body = text[frontmatter_match.end():] if frontmatter_match else text
        body_bytes = len(body.encode("utf-8"))
        notices.append(f"SKILL.md body bytes: {body_bytes:,} / {ANTIGRAVITY_BODY_MAX_BYTES:,}")
        if body_bytes > ANTIGRAVITY_BODY_MAX_BYTES:
            add_error(errors, f"SKILL.md body exceeds Antigravity's 24,000-byte preload limit: {body_bytes:,}")
        skill_line_count = len(text.splitlines())
        if skill_line_count > ANTIGRAVITY_FILE_MAX_LINES:
            add_error(errors, f"SKILL.md exceeds Antigravity's 800-line read limit: {skill_line_count:,}")
        if "TODO" in text or "[TODO" in text:
            add_error(errors, "SKILL.md still contains TODO placeholders")
        for filename in CORE_REFERENCES:
            reference = f"references/{filename}"
            if reference not in text:
                add_error(errors, f"SKILL.md does not reference {reference}")

    yaml_path = root / "agents" / "openai.yaml"
    if yaml_path.is_file():
        yaml_text = yaml_path.read_text(encoding="utf-8-sig")
        for marker in ("interface:", "display_name:", "short_description:"):
            if marker not in yaml_text:
                add_error(errors, f"agents/openai.yaml is missing {marker}")

    tests_path = root / "tests" / "test_cases.jsonl"
    if tests_path.is_file():
        count = validate_jsonl(tests_path, errors)
        notices.append(f"Regression cases: {count}")

    reference_files = sorted(refs_dir.glob("*.md"))
    reference_chars = 0
    for path in reference_files:
        text = path.read_text(encoding="utf-8-sig")
        reference_chars += len(text)
        line_count = len(text.splitlines())
        if path.stat().st_size > ANTIGRAVITY_FILE_MAX_BYTES:
            add_error(
                errors,
                f"{path.relative_to(root)} exceeds Antigravity's 46,080-byte per-read limit: {path.stat().st_size:,}",
            )
        if line_count > ANTIGRAVITY_FILE_MAX_LINES:
            add_error(
                errors,
                f"{path.relative_to(root)} exceeds Antigravity's 800-line per-read limit: {line_count:,}",
            )
        for pattern, label in BAD_REFERENCE_PATTERNS:
            for match in pattern.finditer(text):
                line_number = text.count("\n", 0, match.start()) + 1
                add_error(errors, f"{path.relative_to(root)}:{line_number}: {label}: {match.group(0)}")
        for line_number, token in markdown_outside_code(text):
            add_error(errors, f"{path.relative_to(root)}:{line_number}: over-escaped Markdown: {token}")
        version_blocks = re.findall(r"(?m)^##\s+版本\s*$", text)
        if len(version_blocks) > 1:
            add_error(errors, f"{path.relative_to(root)} has {len(version_blocks)} '## 版本' blocks")
        if len(text) > 8_000:
            warnings.append(f"{path.relative_to(root)} has {len(text):,} characters (limit 8,000)")
    notices.append(f"Reference files: {len(reference_files)}; characters: {reference_chars:,}")
    if reference_chars > 85_000:
        warnings.append(f"Reference set has {reference_chars:,} characters (target 85,000)")

    score_path = refs_dir / "10_中文写作评价量表.md"
    if score_path.is_file() and "× 20" not in score_path.read_text(encoding="utf-8-sig"):
        add_error(errors, "10_中文写作评价量表.md is missing the × 20 percentage conversion")

    total_size = sum(path.stat().st_size for path in root.rglob("*") if path.is_file())
    notices.append(f"Uncompressed package size: {total_size:,} bytes")
    if total_size > 25 * 1024 * 1024:
        add_error(errors, "Uncompressed package exceeds the 25 MiB skill upload limit")
    return errors, warnings, notices


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument(
        "--strict-dirname",
        action="store_true",
        help="require the exact cwos-writing-system directory name",
    )
    args = parser.parse_args()

    root = args.root.resolve()
    errors, warnings, notices = validate(root, args.strict_dirname)
    for notice in notices:
        print(f"INFO: {notice}")
    for warning in warnings:
        print(f"WARN: {warning}")
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"FAIL: {len(errors)} validation error(s)", file=sys.stderr)
        return 1
    print(f"PASS: CWOS skill package is structurally valid ({len(warnings)} warning(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
