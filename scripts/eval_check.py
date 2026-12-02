#!/usr/bin/env python3
"""Validate blind-evaluation score JSONL and summarize descriptive results."""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

DIMENSIONS = ("task", "facts", "structure", "style")
FORMAL_DIMENSIONS = ("task", "facts", "content", "structure", "genre", "style", "norms")
RUBRIC_PATH = Path(__file__).resolve().parents[1] / "references" / "10_中文写作评价量表.md"
VARIANTS = ("A", "B", "C")
UNBLINDING_KEYS = {
    "model", "model_name", "model_version", "provider", "condition",
    "arm", "system_label", "prompt_variant", "configuration",
}


def read_jsonl(path: Path) -> tuple[list[dict], list[str]]:
    rows: list[dict] = []
    errors: list[str] = []
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError) as exc:
        return [], [f"cannot read {path}: {exc}"]
    for number, raw in enumerate(lines, 1):
        if not raw.strip():
            continue
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as exc:
            errors.append(f"{path}:{number}: invalid JSON: {exc}")
            continue
        if not isinstance(value, dict):
            errors.append(f"{path}:{number}: each line must be an object")
            continue
        rows.append(value)
    return rows, errors


def read_weights(path: Path) -> dict[str, list[int]]:
    weights = {}
    for profile, numbers in re.findall(r"(?m)^- (.+?)：([0-9/]+)\s*$", path.read_text(encoding="utf-8-sig")):
        values = list(map(int, numbers.split("/")))
        if len(values) != len(FORMAL_DIMENSIONS) or sum(values) != 100 or profile in weights:
            raise ValueError(f"invalid rubric weights for {profile}")
        weights[profile] = values
    if not weights:
        raise ValueError("no rubric profiles found")
    return weights


def validate_rows(
    rows: list[dict],
    case_map: dict[str, dict],
    *,
    minimum_domains: int = 3,
    require_all_cases: bool = False,
    variants: tuple[str, ...] = VARIANTS,
    weights: dict[str, list[int]] | None = None,
    protocol: bool = False,
) -> tuple[list[str], list[str], dict]:
    errors: list[str] = []
    warnings: list[str] = []
    protocol_errors: list[str] = []
    reviewers: dict[str, set[str]] = defaultdict(set)
    profiles: dict[str, str] = {}
    dimensions = FORMAL_DIMENSIONS if weights is not None else DIMENSIONS
    seen: set[tuple[str, str, str]] = set()
    per_case_reviewer: dict[tuple[str, str], set[str]] = defaultdict(set)
    by_variant: dict[str, list[dict]] = {variant: [] for variant in variants}
    by_domain_variant: dict[tuple[str, str], list[dict]] = defaultdict(list)
    observed_cases: set[str] = set()
    domains: set[str] = set()

    for index, row in enumerate(rows, 1):
        prefix = f"record {index}"
        unblinding = UNBLINDING_KEYS.intersection(k.lower() for k in row)
        if unblinding:
            errors.append(f"{prefix}: unblinding fields present: {', '.join(sorted(unblinding))}")

        case_id = row.get("case_id")
        variant = row.get("variant")
        reviewer = row.get("reviewer")
        domain = row.get("domain")
        if not isinstance(case_id, str) or case_id not in case_map:
            errors.append(f"{prefix}: unknown case_id")
            continue
        observed_cases.add(case_id)
        if variant not in variants:
            errors.append(f"{prefix}: variant must be one of {variants}")
            continue
        if not isinstance(reviewer, str) or not reviewer.strip():
            errors.append(f"{prefix}: reviewer must be a non-empty blind reviewer ID")
            continue
        if not isinstance(domain, str) or not domain.strip():
            errors.append(f"{prefix}: domain is required")
            continue
        domains.add(domain)
        declared_domain = case_map[case_id].get("domain")
        if declared_domain and declared_domain != domain:
            errors.append(f"{prefix}: domain differs from test case metadata")

        reviewer = reviewer.strip()
        key = (case_id, reviewer, variant)
        if key in seen:
            errors.append(f"{prefix}: duplicate case/reviewer/variant")
            continue
        seen.add(key)
        per_case_reviewer[(case_id, reviewer)].add(variant)

        reviewers[case_id].add(reviewer)
        if protocol and (not isinstance(row.get("evidence"), str) or not row["evidence"].strip()):
            protocol_errors.append(f"{prefix}: missing review evidence")
        scores = row.get("scores")
        if not isinstance(scores, dict):
            errors.append(f"{prefix}: scores must be an object")
            continue
        missing = set(dimensions) - set(scores)
        if missing:
            errors.append(f"{prefix}: missing score dimensions: {', '.join(sorted(missing))}")
            continue
        if weights is None and set(FORMAL_DIMENSIONS).issubset(scores):
            errors.append(f"{prefix}: select --scale formal for seven-dimension scores")
            continue
        profile = row.get("profile")
        if weights is not None:
            if not isinstance(profile, str) or profile not in weights:
                errors.append(f"{prefix}: missing or unknown rubric profile")
                continue
            if profiles.setdefault(case_id, profile) != profile:
                errors.append(f"{prefix}: inconsistent rubric profile for {case_id}")
        valid = True
        for dimension in dimensions:
            score = scores[dimension]
            if isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 5:
                errors.append(f"{prefix}: {dimension} score must be an integer from 1 to 5")
                valid = False
        severe_fail = row.get("severe_fail")
        if not isinstance(severe_fail, bool):
            errors.append(f"{prefix}: severe_fail must be true or false")
            valid = False
        if valid:
            normalized = dict(row)
            if weights is None:
                normalized["_overall"] = statistics.mean(scores[d] for d in dimensions)
            else:
                normalized["_overall"] = sum(scores[d] * w for d, w in zip(dimensions, weights[profile])) / 5
            by_variant[variant].append(normalized)
            by_domain_variant[(domain, variant)].append(normalized)

    for key, observed_variants in per_case_reviewer.items():
        if set(variants) != observed_variants:
            errors.append(
                f"{key[0]} reviewer {key[1]}: expected one score for each configured variant {variants}"
            )

    if protocol:
        for case_id, identifiers in reviewers.items():
            if len(identifiers) < 2:
                protocol_errors.append(f"{case_id}: at least two distinct reviewer IDs required")

    if len(domains) < minimum_domains:
        errors.append(f"need at least {minimum_domains} evaluation domains; found {len(domains)}")

    if require_all_cases:
        missing_cases = set(case_map) - observed_cases
        if missing_cases:
            errors.append("missing test cases: " + ", ".join(sorted(missing_cases)))

    for variant in variants:
        if not by_variant[variant]:
            errors.append(f"no valid score records for variant {variant}")

    severe = [
        row for row in rows
        if row.get("variant") in variants and row.get("severe_fail") is True
    ]
    summary = {
        "domains": sorted(domains),
        "protocol_errors": protocol_errors,
        "cases": sorted(observed_cases),
        "variant_means": {
            variant: (
                statistics.mean(row["_overall"] for row in by_variant[variant])
                if by_variant[variant] else None
            )
            for variant in variants
        },
        "dimension_means": {
            variant: {
                dimension: (
                    statistics.mean(row["scores"][dimension] for row in by_variant[variant])
                    if by_variant[variant] else None
                )
                for dimension in dimensions
            }
            for variant in variants
        },
        "domain_variant_means": {
            f"{domain}/{variant}": statistics.mean(row["_overall"] for row in values)
            for (domain, variant), values in sorted(by_domain_variant.items())
        },
        "severe_fail_count": len(severe),
    }
    if severe:
        warnings.append(f"{len(severe)} severe-fail record(s): evaluation is not accepted")
    return errors, warnings, summary


def self_test() -> int:
    case_map = {
        "CWOS-T21": {"domain": "long-doc"},
        "CWOS-T23": {"domain": "standards"},
        "CWOS-T26": {"domain": "narrative"},
    }
    rows = []
    for case_id, metadata in case_map.items():
        for variant in VARIANTS:
            rows.append({
                "case_id": case_id,
                "domain": metadata["domain"],
                "variant": variant,
                "reviewer": "R-01",
                "scores": {"task": 4, "facts": 5, "structure": 4, "style": 4},
                "severe_fail": False,
            })
    errors, warnings, summary = validate_rows(rows, case_map, minimum_domains=3)
    assert not errors and not warnings
    assert summary["variant_means"]["A"] == 4.25
    rows[0]["model_name"] = "hidden"
    errors, _, _ = validate_rows(rows, case_map, minimum_domains=3)
    assert any("unblinding fields" in error for error in errors)
    rows[0].pop("model_name")
    rows[0]["severe_fail"] = True
    errors, warnings, summary = validate_rows(rows, case_map, minimum_domains=3)
    assert not errors
    assert summary["severe_fail_count"] == 1
    assert any("not accepted" in warning for warning in warnings)
    print("PASS: eval_check self-test")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", nargs="?", type=Path)
    parser.add_argument(
        "--cases", type=Path,
        default=Path(__file__).resolve().parents[1] / "tests" / "test_cases.jsonl",
    )
    parser.add_argument("--minimum-domains", type=int, default=3)
    parser.add_argument("--arms", choices=("AB", "ABC"), default="ABC")
    parser.add_argument("--scale", choices=("legacy", "formal"), default="legacy")
    parser.add_argument("--format-only", action="store_true", help="inspect historical records without certifying the protocol")
    parser.add_argument("--require-all-cases", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.minimum_domains < 1:
        parser.error("--minimum-domains must be positive")

    if args.self_test:
        return self_test()
    if args.results is None:
        parser.error("provide a results JSONL file or --self-test")

    cases, case_errors = read_jsonl(args.cases)
    results, result_errors = read_jsonl(args.results)
    case_map = {
        row.get("id"): row for row in cases
        if isinstance(row.get("id"), str)
    }
    errors = case_errors + result_errors
    if not case_map:
        errors.append("test case file contains no valid cases")
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    try:
        weights = read_weights(RUBRIC_PATH) if args.scale == "formal" else None
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    variants = tuple(args.arms)
    errors, warnings, summary = validate_rows(
        results,
        case_map,
        variants=variants,
        weights=weights,
        protocol=not args.format_only,
        minimum_domains=args.minimum_domains,
        require_all_cases=args.require_all_cases,
    )
    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    print(f"INFO: cases={len(summary['cases'])} domains={len(summary['domains'])}")
    unit = "weighted /100" if weights else "descriptive /5"
    for variant in variants:
        mean = summary["variant_means"][variant]
        print(f"INFO: {variant} {unit} mean={mean:.3f}" if mean is not None else f"INFO: {variant} no scores")
        for dimension, value in summary["dimension_means"][variant].items():
            if value is not None:
                print(f"INFO:   {dimension}={value:.3f}")
    for domain_variant, value in summary["domain_variant_means"].items():
        print(f"INFO: domain {domain_variant} {unit} mean={value:.3f}")
    print(f"INFO: severe_fail_count={summary['severe_fail_count']}")
    print("FAIL: invalid evaluation package" if errors else "PASS: score file format is valid")
    if errors:
        return 1
    for issue in summary["protocol_errors"]:
        print(f"PROTOCOL: {issue}", file=sys.stderr)
    if summary["severe_fail_count"]:
        print("FAIL: severe-fail veto")
        return 2
    if summary["protocol_errors"]:
        print("FAIL: review protocol incomplete")
        return 1
    print("INFO: format-only check" if args.format_only else "PASS: recorded protocol requirements met")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
