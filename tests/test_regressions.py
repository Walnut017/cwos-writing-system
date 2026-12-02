"""Behavioral regressions for the public writing and evaluation tools."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from eval_check import FORMAL_DIMENSIONS, RUBRIC_PATH, read_weights
from lint_draft import inspect_text
from validate_cwos import validate_jsonl


class DraftChecks(unittest.TestCase):
    def test_local_bases_and_width(self):
        draft = "销量同比增长２０％。\n库存下降２．５％，维修量增加3%。"
        warnings = inspect_text(draft)[1]
        self.assertEqual(len(warnings), 2)
        self.assertTrue(all("第 2 行" in w for w in warnings))
        self.assertTrue(any("２．５％" in w for w in warnings))

    def test_adjacent_and_separate_comparisons(self):
        for draft in ["与去年同期相比，库存下降2%。", "库存下降2%（同比）。"]:
            self.assertFalse(inspect_text(draft)[1], draft)
        for draft in ["上段解释同比口径。销量增长20%。", "销量同比增长2%而库存下降5%。"]:
            self.assertEqual(len(inspect_text(draft)[1]), 1, draft)


class EvaluationCLI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.file = Path(temp.name) / "scores.jsonl"

    def rows(self, arms="AB", reviewers=("R1", "R2")):
        return [dict(case_id="CWOS-T32", domain="media", variant=v, reviewer=r,
                     scores=dict(task=4, facts=5, structure=4, style=4),
                     evidence="末句说明次日登记", severe_fail=False)
                for v in arms for r in reviewers]

    def evaluate(self, rows, *args):
        self.file.write_text("".join(json.dumps(row) + "\n" for row in rows))
        return subprocess.run([sys.executable, str(ROOT / "scripts/eval_check.py"),
                               str(self.file), "--minimum-domains", "1", *args],
                              text=True, capture_output=True)

    def test_groups_and_missing_partner(self):
        self.assertEqual(self.evaluate(self.rows(), "--arms", "AB").returncode, 0)
        self.assertEqual(self.evaluate(self.rows("ABC")).returncode, 0)
        self.assertEqual(self.evaluate(self.rows()[:-1], "--arms", "AB").returncode, 1)
        self.assertEqual(self.evaluate(self.rows()).returncode, 1)

    def test_format_and_protocol_are_separate(self):
        rows = self.rows(reviewers=("R1",))
        del rows[0]["evidence"]
        result = self.evaluate(rows, "--arms", "AB")
        self.assertIn("format is valid", result.stdout)
        self.assertIn("at least two", result.stderr)
        self.assertIn("missing review evidence", result.stderr)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.evaluate(rows, "--arms", "AB", "--format-only").returncode, 0)

    def test_weighted_and_veto(self):
        weights = read_weights(RUBRIC_PATH)
        self.assertEqual(len(weights), 5)
        rows = self.rows()
        for row in rows:
            row.update(profile="公众传播", scores=dict.fromkeys(FORMAL_DIMENSIONS, 3))
            row["scores"]["facts"] = 5
        args = ("--arms", "AB", "--scale", "formal")
        result = self.evaluate(rows, *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("weighted /100 mean=68.000", result.stdout)
        self.assertEqual(self.evaluate(rows, "--arms", "AB").returncode, 1)
        rows[0]["severe_fail"] = True
        self.assertEqual(self.evaluate(rows, *args).returncode, 2)
        rows[1]["profile"] = "商务职场"
        self.assertEqual(self.evaluate(rows, *args).returncode, 1)

    def test_blinding_and_duplicate_identity(self):
        rows = self.rows()
        rows[0]["model_version"] = "hidden"
        self.assertEqual(self.evaluate(rows, "--arms", "AB").returncode, 1)
        del rows[0]["model_version"]
        rows[1]["reviewer"] = " R1 "
        self.assertEqual(self.evaluate(rows, "--arms", "AB").returncode, 1)


class Corpus(unittest.TestCase):
    def test_public_tasks_match_rubrics(self):
        source = ROOT / "tests/test_cases.jsonl"
        errors = []
        self.assertGreaterEqual(validate_jsonl(source, errors), 34)
        self.assertEqual(errors, [])
        cases = {r["id"]: r for r in map(json.loads, source.read_text().splitlines())}
        self.assertIn("\n\n", cases["CWOS-T19"]["material"])
        self.assertIn("8月5日", cases["CWOS-T20"]["material"])
