#!/usr/bin/env python3
"""Validate the CWOS Agent Skill package."""


from __future__ import annotations


import json
import re
import sys
from pathlib import Path


SKILL_NAME = "cwos-writing-system"
REQUIRED_REFERENCES = [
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
]
REQUIRED_FILES = [
    "SKILL.md",
    "agents/openai.yaml",
    "codex/AGENTS.md",
    "tests/test_cases.jsonl",
    "scripts/validate_cwos.py",
]




def fail(errors: list[str], message: str) -> None:
    errors.append(message)




def parse_frontmatter(text: str, errors: list[str]) -> dict[str, str]:
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        fail(errors, "SKILL.md has no valid YAML frontmatter block")
        return {}


    data: dict[str, str] = {}
    for raw_line in match.group(1).splitlines():
        if not raw_line.strip():
            continue
        if ":" not in raw_line:
            fail(errors, f"Invalid frontmatter line: {raw_line!r}")
            continue
        key, value = raw_line.split(":", 1)
        data[key.strip()] = value.strip().strip('"').strip("'")
    return data




def validate_jsonl(path: Path, errors: list[str]) -> int:
    count = 0
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = raw_line.strip()
        if not line:
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            fail(errors, f"tests/test_cases.jsonl line {line_number}: {exc}")
            continue
        if not isinstance(value, dict):
            fail(errors, f"tests/test_cases.jsonl line {line_number} is not a JSON object")
        count += 1
    if count < 20:
        fail(errors, f"Expected at least 20 regression cases, found {count}")
    return count




def validate(root: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    notices: list[str] = []


    if root.name != SKILL_NAME:
        fail(errors, f"Skill directory must be named {SKILL_NAME!r}; found {root.name!r}")


    for relative in REQUIRED_FILES:
        if not (root / relative).is_file():
            fail(errors, f"Missing required file: {relative}")


    for filename in REQUIRED_REFERENCES:
        path = root / "references" / filename
        if not path.is_file():
            fail(errors, f"Missing reference: references/{filename}")
        elif path.stat().st_size == 0:
            fail(errors, f"Reference is empty: references/{filename}")


    skill_path = root / "SKILL.md"
    if skill_path.is_file():
        text = skill_path.read_text(encoding="utf-8-sig")
        frontmatter = parse_frontmatter(text, errors)
        allowed = {"name", "description"}
        unexpected = sorted(set(frontmatter) - allowed)
        if unexpected:
            fail(errors, "Unexpected frontmatter keys: " + ", ".join(unexpected))
        if frontmatter.get("name") != SKILL_NAME:
            fail(errors, f"Frontmatter name must be {SKILL_NAME!r}")
        description = frontmatter.get("description", "")
        if not description:
            fail(errors, "Frontmatter description is missing")
        elif len(description) > 1024:
            fail(errors, f"Frontmatter description exceeds 1024 characters: {len(description)}")
        if "TODO" in text or "[TODO" in text:
            fail(errors, "SKILL.md still contains TODO placeholders")
        for filename in REQUIRED_REFERENCES:
            reference = f"references/{filename}"
            if reference not in text:
                fail(errors, f"SKILL.md does not reference {reference}")


    yaml_path = root / "agents" / "openai.yaml"
    if yaml_path.is_file():
        yaml_text = yaml_path.read_text(encoding="utf-8-sig")
        for marker in ("interface:", "display_name:", "short_description:"):
            if marker not in yaml_text:
                fail(errors, f"agents/openai.yaml is missing {marker}")


    tests_path = root / "tests" / "test_cases.jsonl"
    if tests_path.is_file():
        count = validate_jsonl(tests_path, errors)
        notices.append(f"Regression cases: {count}")


    total_size = sum(path.stat().st_size for path in root.rglob("*") if path.is_file())
    notices.append(f"Uncompressed package size: {total_size:,} bytes")
    if total_size > 25 * 1024 * 1024:
        fail(errors, "Uncompressed package exceeds the 25 MiB skill upload limit")


    return errors, notices




def main() -> int:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    errors, notices = validate(root)
    for notice in notices:
        print(f"INFO: {notice}")
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"FAIL: {len(errors)} validation error(s)", file=sys.stderr)
        return 1
    print("PASS: CWOS skill package is structurally valid")
    return 0




if __name__ == "__main__":
    raise SystemExit(main())
