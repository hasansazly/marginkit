from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from examples.promptfoo_export import convert, project
from marginkit import compare


def case(ok=True, cost=Decimal("1"), task="test-1"):
    return {"success": ok, "failureReason": 0 if ok else 1,
            "response": {"cached": False, "cost": cost, "output": "private output"},
            "gradingResult": {"pass": ok, "componentResults": [
                {"pass": ok, "assertion": {"type": "equals"}}]},
            "testCase": {"metadata": {"marginkit_account": "acct-1", "marginkit_case": task},
                         "vars": {"lead": "private data"}}}


def export(*rows):
    return {"results": {"results": list(rows)}}


class TestPromptfooLocalExample(unittest.TestCase):
    def test_only_projected_fields_and_failed_response_cost_survive(self):
        failed = case(False, Decimal("0.4"), "test-2")
        failed["error"] = failed["gradingResult"]["reason"] = "assertion failed"
        base = project(export(case(), failed), "base")
        self.assertEqual(set(base["acct-1", "test-1"]), {"account", "task", "ok", "events"})
        self.assertFalse(base["acct-1", "test-2"]["ok"])
        self.assertEqual(base["acct-1", "test-2"]["events"],
                         [["response", "provider_usd_nano", 400_000_000]])
        policy = dict(rates={"provider_usd_nano": 1}, prices={"acct-1": 10**12},
                      margin_bp=0, quality_bp=0, growth_bp=1000)
        change = project(export(case(cost=Decimal("1.2")),
                                case(False, Decimal("0.4"), "test-2")), "candidate")
        result = compare(base.values(), change.values(), policy)["acct-1"]
        self.assertEqual(result["base"]["cost"], 1_400_000_000)
        self.assertEqual(result["base"]["wins"], 1)
        self.assertEqual(result["failures"], ["cost per success growth"])

    def test_unknown_cost_cache_no_grade_and_non_quality_assertion_fail(self):
        original = case(cost=0)
        absent, cached, ungraded, mixed, infra = (deepcopy(original) for _ in range(5))
        del absent["response"]["cost"]
        absent["cost"] = 0
        cached["response"]["cached"] = True
        ungraded["gradingResult"]["componentResults"] = []
        mixed["gradingResult"]["componentResults"][0]["assertion"]["type"] = "cost"
        infra["failureReason"] = 2
        for invalid in (absent, cached, ungraded, mixed, infra, case(cost=Decimal("NaN"))):
            with self.subTest(row=invalid):
                with self.assertRaisesRegex(ValueError, "row 1"):
                    project(export(invalid), "base")
        self.assertEqual(project(export(original), "base")["acct-1", "test-1"]["events"],
                         [["response", "provider_usd_nano", 0]])

    def test_duplicate_and_nonmatching_keys_fail_before_output(self):
        with self.assertRaisesRegex(ValueError, "duplicate account/case"):
            project(export(case(), case()), "base")
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            left, right, output = root / "a.json", root / "b.json", root / "out"
            left.write_text(json.dumps(export(case(cost=1))), encoding="utf-8")
            right.write_text(json.dumps(export(case(cost=1, task="other"))), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "identical"):
                convert(left, right, output)
            self.assertFalse(output.exists())

    def test_cli_rejects_changed_inputs_and_quality_definition_for_same_keys(self):
        root = Path(__file__).resolve().parent
        original = case(cost=1)
        original["gradingResult"]["componentResults"][0]["assertion"]["value"] = "expected"
        changed_input, changed_assertion, changed_type = (deepcopy(original) for _ in range(3))
        changed_input["testCase"]["vars"]["lead"] = "private different input"
        changed_assertion["gradingResult"]["componentResults"][0]["assertion"]["value"] = "easier"
        original["testCase"]["vars"]["flag"] = True
        for changed in (changed_input, changed_assertion):
            changed["testCase"]["vars"]["flag"] = True
        changed_type["testCase"]["vars"]["flag"] = 1
        with TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            left, right, output = tmp / "a.json", tmp / "b.json", tmp / "out"
            left.write_text(json.dumps(export(original)), encoding="utf-8")
            for i, changed in enumerate((changed_input, changed_assertion, changed_type)):
                output = tmp / f"out-{i}"
                with self.subTest(changed=i):
                    right.write_text(json.dumps(export(changed)), encoding="utf-8")
                    run = subprocess.run(
                        [sys.executable, root / "examples/promptfoo_export.py",
                         left, right, output], capture_output=True, text=True)
                    self.assertEqual(run.returncode, 2)
                    self.assertIn("test inputs or quality assertions differ", run.stderr)
                    for private in ("private different input", "private data", "acct-1", "test-1", "easier"):
                        self.assertNotIn(private, run.stderr)
                    self.assertFalse(output.exists())

    def test_cli_accepts_changed_response_and_verdict_with_same_contract(self):
        root = Path(__file__).resolve().parent
        before, after = case(cost=1), case(False, cost=2)
        after["response"]["output"] = "different private output"
        before["prompt"] = {"raw": "old prompt"}
        after["prompt"] = {"raw": "new prompt"}
        with TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            left, right, output = tmp / "a.json", tmp / "b.json", tmp / "out"
            for path, row in ((left, before), (right, after)):
                path.write_text(json.dumps(export(row)), encoding="utf-8")
            run = subprocess.run([sys.executable, root / "examples/promptfoo_export.py",
                                  left, right, output], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertFalse(json.loads((output / "candidate.jsonl").read_text())["ok"])

    def test_demo_blocks_only_one_workspace_and_deduplicates_control(self):
        root = Path(__file__).resolve().parent
        with TemporaryDirectory() as tmp:
            demo = Path(tmp) / "demo"
            subprocess.run([sys.executable, root / "examples/enrichment_demo.py", demo],
                           check=True, capture_output=True)
            for path, status, failures in (
                ("control.jsonl", 0, {}),
                ("ledgers/candidate.jsonl", 1, {"workspace-07": ["cost per success growth"]}),
            ):
                actual = subprocess.run(
                    [sys.executable, root / "marginkit.py", demo / "policy.json",
                     demo / "ledgers/base.jsonl", demo / path], capture_output=True,
                )
                self.assertEqual(actual.returncode, status, actual.stderr)
                report = json.loads(actual.stdout)
                self.assertEqual({a: r["failures"] for a, r in report.items() if r["failures"]},
                                 failures)
                self.assertEqual(sum(r["candidate"]["wins"] for r in report.values()), 80)
                self.assertEqual(sum(r["candidate"]["cost"] for r in report.values()),
                                 84 * 10**9 if status else 80 * 10**9)
