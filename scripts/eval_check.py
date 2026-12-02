#!/usr/bin/env python3
"""Validate blind-evaluation score JSONL and summarize descriptive results."""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

DIMENSIONS = ("task", "facts", "structure", "style")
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


def validate_rows(
    rows: list[dict],
    case_map: dict[str, dict],
    *,
    minimum_domains: int = 3,
    require_all_cases: bool = False,
) -> tuple[list[str], list[str], dict]:
    errors: list[str] = []
    warnings: list[str] = []
    seen: set[tuple[str, str, str]] = set()
    per_case_reviewer: dict[tuple[str, str], set[str]] = defaultdict(set)
    by_variant: dict[str, list[dict]] = {variant: [] for variant in VARIANTS}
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
        if variant not in VARIANTS:
            errors.append(f"{prefix}: variant must be A, B, or C")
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

        key = (case_id, reviewer, variant)
        if key in seen:
            errors.append(f"{prefix}: duplicate case/reviewer/variant")
            continue
        seen.add(key)
        per_case_reviewer[(case_id, reviewer)].add(variant)

        scores = row.get("scores")
        if not isinstance(scores, dict):
            errors.append(f"{prefix}: scores must be an object")
            continue
        missing = set(DIMENSIONS) - set(scores)
        if missing:
            errors.append(f"{prefix}: missing score dimensions: {', '.join(sorted(missing))}")
            continue
        valid = True
        for dimension in DIMENSIONS:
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
            normalized["_overall"] = statistics.mean(scores[d] for d in DIMENSIONS)
            by_variant[variant].append(normalized)
            by_domain_variant[(domain, variant)].append(normalized)

    for key, variants in per_case_reviewer.items():
        if set(VARIANTS) != variants:
            errors.append(
                f"{key[0]} reviewer {key[1]}: expected one score for each A/B/C variant"
            )

    if len(domains) < minimum_domains:
        errors.append(f"need at least {minimum_domains} evaluation domains; found {len(domains)}")

    if require_all_cases:
        missing_cases = set(case_map) - observed_cases
        if missing_cases:
            errors.append("missing test cases: " + ", ".join(sorted(missing_cases)))

    for variant in VARIANTS:
        if not by_variant[variant]:
            errors.append(f"no valid score records for variant {variant}")

    severe = [
        row for row in rows
        if row.get("variant") in VARIANTS and row.get("severe_fail") is True
    ]
    summary = {
        "domains": sorted(domains),
        "cases": sorted(observed_cases),
        "variant_means": {
            variant: (
                statistics.mean(row["_overall"] for row in by_variant[variant])
                if by_variant[variant] else None
            )
            for variant in VARIANTS
        },
        "dimension_means": {
            variant: {
                dimension: (
                    statistics.mean(row["scores"][dimension] for row in by_variant[variant])
                    if by_variant[variant] else None
                )
                for dimension in DIMENSIONS
            }
            for variant in VARIANTS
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
    parser.add_argument("--require-all-cases", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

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

    errors, warnings, summary = validate_rows(
        results,
        case_map,
        minimum_domains=args.minimum_domains,
        require_all_cases=args.require_all_cases,
    )
    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    print(f"INFO: cases={len(summary['cases'])} domains={len(summary['domains'])}")
    for variant in VARIANTS:
        mean = summary["variant_means"][variant]
        print(f"INFO: {variant} descriptive mean={mean:.3f}" if mean is not None else f"INFO: {variant} no scores")
        for dimension, value in summary["dimension_means"][variant].items():
            if value is not None:
                print(f"INFO:   {dimension}={value:.3f}")
    for domain_variant, value in summary["domain_variant_means"].items():
        print(f"INFO: domain {domain_variant} descriptive mean={value:.3f}")
    print(f"INFO: severe_fail_count={summary['severe_fail_count']}")
    print("FAIL: invalid evaluation package" if errors else "PASS: score file format is valid")
    if errors:
        return 1
    return 2 if summary["severe_fail_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
