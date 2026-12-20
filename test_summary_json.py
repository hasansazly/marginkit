import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from marginkit import counts_summary


class CountsSummaryTests(unittest.TestCase):
    def test_multiple_reasons_count_one_block_and_hide_metadata(self):
        report = {
            "internal-customer": {"failures": ["quality", "margin", "cost per success growth"],
                                  "task_drivers": ["internal-task"], "cost": 6291243},
            "another-customer": {"failures": ["margin"]},
            "passing-customer": {"failures": []},
        }
        self.assertEqual(counts_summary(report), {
            "schema_version": 1, "decision": "blocked", "accounts_checked": 3,
            "accounts_blocked": 2,
            "accounts_by_reason": {"quality": 1, "margin": 2, "cost_per_success_growth": 1},
        })

    def test_cli_pass_block_invalid_and_no_overwrite(self):
        root = Path(__file__).resolve().parent
        with TemporaryDirectory() as temp:
            out = Path(temp) / "counts.json"
            def run(candidate, dest):
                return subprocess.run([sys.executable, str(root / "marginkit.py"),
                                       "policy.json", "base.jsonl", candidate,
                                       "--summary-json", str(dest)],
                                      cwd=root, capture_output=True, text=True)
            self.assertEqual(run("base.jsonl", out).returncode, 0)
            passed = out.read_bytes()
            self.assertEqual(json.loads(passed)["decision"], "pass")
            self.assertEqual(run("candidate.jsonl", out).returncode, 2)
            self.assertEqual(out.read_bytes(), passed)
            blocked = out.with_name("blocked.json")
            result = run("candidate.jsonl", blocked)
            self.assertEqual(result.returncode, 1)
            self.assertNotEqual(set(json.loads(result.stdout)), set(json.loads(blocked.read_bytes())))
            data = json.loads(blocked.read_bytes())
            self.assertEqual(data["decision"], "blocked")
            self.assertEqual(data["accounts_blocked"], 1)
            invalid = out.with_name("invalid.json")
            self.assertEqual(run("missing.jsonl", invalid).returncode, 2)
            self.assertFalse(invalid.exists())
