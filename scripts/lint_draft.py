#!/usr/bin/env python3
"""Flag deterministic draft issues without rewriting the text."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PLACEHOLDER = re.compile(
    r"\[(?:待核|待确认|待补充|待审批确认)(?:[:：][^\]]*)?\]"
    r"|\b(?:TODO|TBD|FIXME|XXX)\b|待补充"
)
RISK_TERMS = (
    "保证", "确保", "全面实现", "行业领先", "行业第一",
    "显著提升", "显著降低", "零风险", "彻底解决",
)
PERCENT_CHANGE = re.compile(
    r"(?:下降|减少|降低|增加|上升|增长|提高|提升)[^。\n]{0,12}\d+(?:\.\d+)?\s*%"
)
HAS_BASE = re.compile(r"基期|基线|相比|相较|同比|环比|较上期|百分点")


def _line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def inspect_text(
    text: str,
    *,
    min_chars: int | None = None,
    max_chars: int | None = None,
    max_paragraph_chars: int | None = None,
    required_headings: list[str] | None = None,
    check_heading_order: bool = False,
) -> tuple[list[str], list[str], dict[str, int]]:
    text = text.lstrip("\ufeff")
    errors: list[str] = []
    warnings: list[str] = []
    char_count = len(text)

    if min_chars is not None and char_count < min_chars:
        errors.append(f"正文字符数 {char_count} 小于下限 {min_chars}")
    if max_chars is not None and char_count > max_chars:
        errors.append(f"正文字符数 {char_count} 超过上限 {max_chars}")

    paragraphs = [p for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    if max_paragraph_chars is not None:
        for index, paragraph in enumerate(paragraphs, 1):
            size = len(paragraph.strip())
            if size > max_paragraph_chars:
                warnings.append(f"第 {index} 段有 {size} 字符，超过提示值 {max_paragraph_chars}")

    headings = [line.strip() for line in text.splitlines() if re.match(r"^\s{0,3}#{1,6}\s+", line)]
    heading_positions: list[int] = []
    for required in required_headings or []:
        pattern = re.compile(r"^\s{0,3}#{1,6}\s+" + re.escape(required) + r"\s*#*\s*$", re.M)
        match = pattern.search(text)
        if not match:
            errors.append(f"缺少必需标题：{required}")
        else:
            heading_positions.append(match.start())
    if check_heading_order and heading_positions != sorted(heading_positions):
        errors.append("必需标题的顺序不符合给定顺序")

    placeholder_count = 0
    for match in PLACEHOLDER.finditer(text):
        placeholder_count += 1
        warnings.append(
            f"第 {_line_number(text, match.start())} 行含待补占位符：{match.group(0)}"
        )

    risk_count = 0
    for term in RISK_TERMS:
        start = 0
        while True:
            offset = text.find(term, start)
            if offset < 0:
                break
            risk_count += 1
            warnings.append(f"第 {_line_number(text, offset)} 行含需核验的强断言：{term}")
            start = offset + len(term)

    percent_matches = list(PERCENT_CHANGE.finditer(text))
    if percent_matches and not HAS_BASE.search(text):
        warnings.append("出现百分比变化表述；请核对基数、比较区间以及是否应写为百分点。")
    if "%" in text and "百分点" in text:
        warnings.append("同一文本同时出现 % 与百分点；请核对单位和计算口径。")

    stats = {
        "characters": char_count,
        "paragraphs": len(paragraphs),
        "headings": len(headings),
        "placeholders": placeholder_count,
        "risk_terms": risk_count,
    }
    return errors, sorted(set(warnings)), stats


def self_test() -> int:
    good = "# 摘要\n\n已核实的文本。"
    errors, warnings, stats = inspect_text(
        good, min_chars=1, required_headings=["摘要"], check_heading_order=True
    )
    assert not errors and not warnings and stats["headings"] == 1

    risky = "# 草稿\n\n[待核] 项目保证全面实现，能耗下降 2%，另下降 3 个百分点。"
    errors, warnings, stats = inspect_text(
        risky,
        required_headings=["草稿", "结论"],
        check_heading_order=True,
    )
    assert any("缺少必需标题" in item for item in errors)
    assert stats["placeholders"] == 1 and stats["risk_terms"] >= 2
    assert any("百分点" in item for item in warnings)

    order_errors, _, _ = inspect_text(
        "# 结论\n\n# 依据\n", required_headings=["依据", "结论"], check_heading_order=True
    )
    assert any("顺序" in item for item in order_errors)
    print("PASS: lint_draft self-test")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, help="UTF-8 draft to inspect")
    parser.add_argument("--min-chars", type=int)
    parser.add_argument("--max-chars", type=int)
    parser.add_argument("--max-paragraph-chars", type=int)
    parser.add_argument("--require-heading", action="append", default=[])
    parser.add_argument("--check-heading-order", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        return self_test()
    if args.file is None:
        parser.error("provide a draft file or --self-test")

    try:
        text = args.file.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        print(f"ERROR: cannot read draft: {exc}", file=sys.stderr)
        return 1

    errors, warnings, stats = inspect_text(
        text,
        min_chars=args.min_chars,
        max_chars=args.max_chars,
        max_paragraph_chars=args.max_paragraph_chars,
        required_headings=args.require_heading,
        check_heading_order=args.check_heading_order,
    )
    print(
        "INFO: "
        f"characters={stats['characters']} paragraphs={stats['paragraphs']} "
        f"headings={stats['headings']}"
    )
    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    print("FAIL: draft checks require attention" if errors else "PASS: deterministic checks complete")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
