"""CLI-level checks for explicitly measured zero-token workloads."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_usage import A, O


class ZeroUsageTests(unittest.TestCase):
    def test_zero_provider_usage_and_positive_regression(self):
        # Complete counters and prices: zero work is explicit rather than missing.
        openai = dict(O, usage=dict(input_tokens=0, output_tokens=0,
                                    input_tokens_details=dict(cached_tokens=0)))
        anthropic = dict(A, usage=dict(input_tokens=0, output_tokens=0,
                                       cache_read_input_tokens=0,
                                       cache_creation_input_tokens=0))
        rates = {f"{provider}/m/{meter}": 2 for provider in ("openai", "anthropic")
                 for meter in ("input", "output", "cached", "write5m", "write1h")}
        policy = dict(rates=rates, prices={"tenant": 100}, margin_bp=0,
                      quality_bp=10000, growth_bp=0)
        cli = Path(__file__).with_name("marginkit.py")
        for call in (openai, anthropic):
            with self.subTest(provider=call["provider"]), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "policy").write_text(json.dumps(policy))
                row = dict(account="tenant", task="x", ok=True, calls=[call, call])
                (root / "base").write_text(json.dumps(row) + "\n")

                def check(candidate, exit_code, expected_cost):
                    (root / "candidate").write_text(json.dumps(candidate) + "\n")
                    proc = subprocess.run(
                        [sys.executable, str(cli), str(root / "policy"),
                         str(root / "base"), str(root / "candidate")],
                        capture_output=True, text=True)
                    self.assertEqual(proc.returncode, exit_code, proc.stderr)
                    result = json.loads(proc.stdout)["tenant"]
                    self.assertEqual(result["base"]["cost"], 0)
                    self.assertEqual(result["candidate"]["cost"], expected_cost)
                    self.assertEqual(result["failures"],
                                     ["cost per success growth"] if exit_code else [])

                check(row, 0, 0)
                positive = dict(call, usage=dict(call["usage"], output_tokens=1))
                check(dict(row, calls=[positive]), 1, 2)

    def test_missing_usage_still_invalid(self):
        from marginkit import compare
        policy = dict(rates={}, prices={"tenant": 100}, margin_bp=0,
                      quality_bp=0, growth_bp=0)
        for row in (
            dict(account="tenant", task="x", ok=True, events=[]),
            dict(account="tenant", task="x", ok=True, calls=[]),
        ):
            with self.assertRaises(ValueError):
                compare([row], [row], policy)

    def test_explicit_zero_usage_still_requires_meter_rates(self):
        from marginkit import compare
        policy = dict(rates={"openai/m/input": 1, "openai/m/cached": 1},
                      prices={"tenant": 100}, margin_bp=0, quality_bp=0, growth_bp=0)
        zero = dict(O, usage=dict(input_tokens=0, output_tokens=0,
                                  input_tokens_details=dict(cached_tokens=0)))
        row = dict(account="tenant", task="x", ok=True, calls=[zero])
        with self.assertRaises(KeyError):
            compare([row], [row], policy)
