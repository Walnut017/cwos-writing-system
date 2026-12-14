#!/usr/bin/env python3
"""Validate blind-evaluation score JSONL and summarize 7-dim weighted or legacy 4-dim results."""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

LEGACY_DIMENSIONS = ("task", "facts", "structure", "style")
SEVEN_DIMENSIONS = (
    "task",
    "facts",
    "insight",
    "structure",
    "role_genre",
    "expression",
    "compliance",
)
ALL_VARIANTS = ("A", "B", "C")
UNBLINDING_KEYS = {
    "model", "model_name", "model_version", "provider", "condition",
    "arm", "system_label", "prompt_variant", "configuration",
}

# Weights aligned with references/10_中文写作评价量表.md (each sums to 100)
RUBRIC_WEIGHTS: dict[str, dict[str, int]] = {
    "speech_insight": {
        "task": 15, "facts": 15, "insight": 20, "structure": 15,
        "role_genre": 15, "expression": 15, "compliance": 5,
    },
    "commentary": {
        "task": 10, "facts": 15, "insight": 25, "structure": 15,
        "role_genre": 10, "expression": 20, "compliance": 5,
    },
    "feature_narrative": {
        "task": 10, "facts": 15, "insight": 15, "structure": 15,
        "role_genre": 15, "expression": 25, "compliance": 5,
    },
    "formal_high_risk": {
        "task": 15, "facts": 25, "insight": 10, "structure": 10,
        "role_genre": 20, "expression": 5, "compliance": 15,
    },
    "technical": {
        "task": 10, "facts": 25, "insight": 15, "structure": 20,
        "role_genre": 10, "expression": 10, "compliance": 10,
    },
    "business": {
        "task": 15, "facts": 15, "insight": 15, "structure": 20,
        "role_genre": 15, "expression": 10, "compliance": 10,
    },
    "literary": {
        "task": 10, "facts": 10, "insight": 20, "structure": 15,
        "role_genre": 15, "expression": 25, "compliance": 5,
    },
}

DOMAIN_TO_RUBRIC = {
    "speech-insight": "speech_insight",
    "commentary": "commentary",
    "feature-narrative": "feature_narrative",
    "documentary": "feature_narrative",
    "narrative": "feature_narrative",
    "human-voice": "feature_narrative",
    "authority": "formal_high_risk",
    "standards": "formal_high_risk",
    "long-doc": "formal_high_risk",
    "ocr": "formal_high_risk",
    "template": "formal_high_risk",
    "review": "formal_high_risk",
    "quantitative": "technical",
    "lint-boundary": "technical",
    "evaluation": "technical",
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


def parse_variants(raw: str) -> tuple[str, ...]:
    items = tuple(dict.fromkeys(v.strip().upper() for v in raw.split(",") if v.strip()))
    if len(items) < 2 or any(v not in ALL_VARIANTS for v in items):
        raise ValueError("variants must contain at least two of A, B, C (e.g. 'A,B' or 'A,B,C')")
    return items


def _score_row(scores: dict, domain: str, rubric_override: str | None) -> tuple[str, float, float | None, list[str]]:
    """Return (mode, overall_1_to_5, weighted_pct_or_None, errors)."""
    errs: list[str] = []
    keys = set(scores)
    if set(SEVEN_DIMENSIONS).issubset(keys):
        mode = "7dim"
        dims = SEVEN_DIMENSIONS
    elif set(LEGACY_DIMENSIONS).issubset(keys):
        mode = "4dim"
        dims = LEGACY_DIMENSIONS
    else:
        missing7 = sorted(set(SEVEN_DIMENSIONS) - keys)
        missing4 = sorted(set(LEGACY_DIMENSIONS) - keys)
        errs.append(
            f"missing score dimensions (7-dim missing: {', '.join(missing7)}; "
            f"4-dim missing: {', '.join(missing4)})"
        )
        return "invalid", 0.0, None, errs

    for dimension in dims:
        score = scores[dimension]
        if isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 5:
            errs.append(f"{dimension} score must be an integer from 1 to 5")

    if "voice" in scores:
        voice = scores["voice"]
        if isinstance(voice, bool) or not isinstance(voice, int) or not 1 <= voice <= 5:
            errs.append("voice score must be an integer from 1 to 5")

    if errs:
        return mode, 0.0, None, errs

    if mode == "7dim":
        rubric_key = rubric_override or DOMAIN_TO_RUBRIC.get(domain, "business")
        if rubric_key not in RUBRIC_WEIGHTS:
            errs.append(f"unknown rubric profile {rubric_key!r}")
            return mode, 0.0, None, errs
        weights = RUBRIC_WEIGHTS[rubric_key]
        weighted_sum = sum(scores[d] * weights[d] for d in SEVEN_DIMENSIONS)
        weighted_pct = weighted_sum / 100.0 * 20.0
        overall = weighted_sum / 100.0
        return mode, overall, weighted_pct, errs

    overall = statistics.mean(scores[d] for d in LEGACY_DIMENSIONS)
    return mode, overall, None, errs


def validate_rows(
    rows: list[dict],
    case_map: dict[str, dict],
    *,
    expected_variants: tuple[str, ...] = ("A", "B"),
    minimum_domains: int = 3,
    require_all_cases: bool = False,
) -> tuple[list[str], list[str], dict]:
    errors: list[str] = []
    warnings: list[str] = []
    seen: set[tuple[str, str, str]] = set()
    per_case_reviewer: dict[tuple[str, str], set[str]] = defaultdict(set)
    by_variant: dict[str, list[dict]] = {variant: [] for variant in expected_variants}
    by_domain_variant: dict[tuple[str, str], list[dict]] = defaultdict(list)
    observed_cases: set[str] = set()
    domains: set[str] = set()
    modes_seen: set[str] = set()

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
        if variant not in expected_variants:
            errors.append(f"{prefix}: variant must be one of {', '.join(expected_variants)}")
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
        rubric_override = row.get("rubric")
        if rubric_override is not None and not isinstance(rubric_override, str):
            errors.append(f"{prefix}: rubric must be a string when provided")
            continue

        mode, overall, weighted_pct, score_errors = _score_row(scores, domain, rubric_override)
        for err in score_errors:
            errors.append(f"{prefix}: {err}")

        severe_fail = row.get("severe_fail")
        if not isinstance(severe_fail, bool):
            errors.append(f"{prefix}: severe_fail must be true or false")
            continue

        if not score_errors:
            modes_seen.add(mode)
            normalized = dict(row)
            normalized["_mode"] = mode
            normalized["_overall"] = overall
            normalized["_weighted_pct"] = weighted_pct
            by_variant[variant].append(normalized)
            by_domain_variant[(domain, variant)].append(normalized)

    if len(modes_seen) > 1:
        errors.append("mixed 4-dim and 7-dim score records within the same evaluation file")

    expected_set = set(expected_variants)
    for key, variants in per_case_reviewer.items():
        if expected_set != variants:
            errors.append(
                f"{key[0]} reviewer {key[1]}: expected one score for each variant in {', '.join(expected_variants)}"
            )

    if len(domains) < minimum_domains:
        errors.append(f"need at least {minimum_domains} evaluation domains; found {len(domains)}")

    if require_all_cases:
        missing_cases = set(case_map) - observed_cases
        if missing_cases:
            errors.append("missing test cases: " + ", ".join(sorted(missing_cases)))

    for variant in expected_variants:
        if not by_variant[variant]:
            errors.append(f"no valid score records for variant {variant}")

    active_mode = next(iter(modes_seen), "7dim")
    dims_to_report = SEVEN_DIMENSIONS if active_mode == "7dim" else LEGACY_DIMENSIONS

    severe = [
        row for row in rows
        if row.get("variant") in expected_variants and row.get("severe_fail") is True
    ]

    summary = {
        "mode": active_mode,
        "variants": list(expected_variants),
        "domains": sorted(domains),
        "cases": sorted(observed_cases),
        "variant_means": {
            variant: (
                statistics.mean(row["_overall"] for row in by_variant[variant])
                if by_variant[variant] else None
            )
            for variant in expected_variants
        },
        "variant_weighted_pct": {
            variant: (
                statistics.mean(row["_weighted_pct"] for row in by_variant[variant])
                if by_variant[variant] and active_mode == "7dim" else None
            )
            for variant in expected_variants
        },
        "voice_means": {
            variant: (
                statistics.mean(
                    row["scores"]["voice"] for row in by_variant[variant] if "voice" in row["scores"]
                )
                if any("voice" in row["scores"] for row in by_variant[variant]) else None
            )
            for variant in expected_variants
        },
        "dimension_means": {
            variant: {
                dimension: (
                    statistics.mean(row["scores"][dimension] for row in by_variant[variant])
                    if by_variant[variant] else None
                )
                for dimension in dims_to_report
            }
            for variant in expected_variants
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
    # 1. v3.0 7-dim A/B test with voice sub-score (public user without private KB)
    case_map_7 = {
        "CWOS-T31": {"domain": "speech-insight"},
        "CWOS-T36": {"domain": "commentary"},
        "CWOS-T40": {"domain": "feature-narrative"},
    }
    rows_7 = []
    for case_id, meta in case_map_7.items():
        for variant, boost in (("A", 0), ("B", 1)):
            rows_7.append({
                "case_id": case_id,
                "domain": meta["domain"],
                "variant": variant,
                "reviewer": "R-01",
                "scores": {
                    "task": 4,
                    "facts": 5,
                    "insight": 3 + boost,
                    "structure": 4,
                    "role_genre": 4,
                    "expression": 3 + boost,
                    "compliance": 5,
                    "voice": 3 + boost,
                },
                "severe_fail": False,
            })
    errors, warnings, summary = validate_rows(
        rows_7, case_map_7, expected_variants=("A", "B"), minimum_domains=3
    )
    assert not errors and not warnings
    assert summary["mode"] == "7dim"
    assert summary["variant_weighted_pct"]["B"] > summary["variant_weighted_pct"]["A"]
    assert summary["voice_means"]["B"] == 4.0

    # 2. Legacy 4-dim A/B/C test + unblinding & severe_fail checks
    case_map_4 = {
        "CWOS-T21": {"domain": "long-doc"},
        "CWOS-T23": {"domain": "standards"},
        "CWOS-T26": {"domain": "documentary"},
    }
    rows_4 = []
    for case_id, meta in case_map_4.items():
        for variant in ("A", "B", "C"):
            rows_4.append({
                "case_id": case_id,
                "domain": meta["domain"],
                "variant": variant,
                "reviewer": "R-01",
                "scores": {"task": 4, "facts": 5, "structure": 4, "style": 4},
                "severe_fail": False,
            })
    errors, warnings, summary = validate_rows(
        rows_4, case_map_4, expected_variants=("A", "B", "C"), minimum_domains=3
    )
    assert not errors and not warnings
    assert summary["mode"] == "4dim" and summary["variant_means"]["A"] == 4.25

    rows_4[0]["model_name"] = "hidden"
    errors, _, _ = validate_rows(rows_4, case_map_4, expected_variants=("A", "B", "C"), minimum_domains=3)
    assert any("unblinding fields" in error for error in errors)
    rows_4[0].pop("model_name")

    rows_4[0]["severe_fail"] = True
    errors, warnings, summary = validate_rows(
        rows_4, case_map_4, expected_variants=("A", "B", "C"), minimum_domains=3
    )
    assert not errors and summary["severe_fail_count"] == 1
    assert any("not accepted" in warning for warning in warnings)

    print("PASS: eval_check self-test")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", nargs="?", type=Path)
    parser.add_argument(
        "--cases",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "tests" / "test_cases.jsonl",
    )
    parser.add_argument(
        "--variants",
        default="A,B",
        help="comma-separated blind variants to require (default: A,B; use A,B,C when private KB is evaluated)",
    )
    parser.add_argument("--minimum-domains", type=int, default=3)
    parser.add_argument("--require-all-cases", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        return self_test()
    if args.results is None:
        parser.error("provide a results JSONL file or --self-test")

    try:
        expected_variants = parse_variants(args.variants)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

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
        expected_variants=expected_variants,
        minimum_domains=args.minimum_domains,
        require_all_cases=args.require_all_cases,
    )
    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    print(
        f"INFO: mode={summary['mode']} variants={','.join(summary['variants'])} "
        f"cases={len(summary['cases'])} domains={len(summary['domains'])}"
    )
    for variant in expected_variants:
        mean = summary["variant_means"][variant]
        pct = summary["variant_weighted_pct"][variant]
        voice = summary["voice_means"][variant]
        if mean is not None:
            pct_str = f" weighted_pct={pct:.2f}/100" if pct is not None else ""
            voice_str = f" voice={voice:.3f}" if voice is not None else ""
            print(f"INFO: {variant} mean={mean:.3f}{pct_str}{voice_str}")
        else:
            print(f"INFO: {variant} no scores")
        for dimension, value in summary["dimension_means"][variant].items():
            if value is not None:
                print(f"INFO:   {dimension}={value:.3f}")
    for domain_variant, value in summary["domain_variant_means"].items():
        print(f"INFO: domain {domain_variant} mean={value:.3f}")
    print(f"INFO: severe_fail_count={summary['severe_fail_count']}")
    print("FAIL: invalid evaluation package" if errors else "PASS: score file format is valid")
    if errors:
        return 1
    return 2 if summary["severe_fail_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
