"""Exercise the composite action's actual shell body without GitHub credentials."""
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import textwrap
import unittest

ROOT = Path(__file__).resolve().parent


@unittest.skipUnless(shutil.which("bash") and shutil.which("python3"), "requires Bash and python3")
class ActionOutputTests(unittest.TestCase):
    def run_action(self, candidate="base.jsonl", report=None, producer_status=None, mode="counts"):
        script = textwrap.dedent((ROOT / "action.yml").read_text(encoding="utf8").split("      run: |\n", 1)[1])
        with TemporaryDirectory() as directory:
            temp = Path(directory)
            output = temp / "outputs"
            summary = temp / "summary"
            output.touch()
            summary.touch()
            action = ROOT
            if producer_status is not None:
                action = temp
                (temp / "marginkit.py").write_text(textwrap.dedent(f"""\
                    import json, sys
                    from pathlib import Path
                    def main():
                        report = {report!r}
                        if report is not None:
                            Path(sys.argv[sys.argv.index("--summary-json") + 1]).write_text(json.dumps(report))
                        print("private-marker", file=sys.stderr)
                        return {producer_status}
                    """), encoding="utf8")
            proc = subprocess.run(
                ["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", script],
                cwd=ROOT, capture_output=True, text=True,
                env=dict(os.environ, POLICY="policy.json", BASE="base.jsonl", NEXT=candidate,
                         SUMMARY_MODE=mode, GITHUB_ACTION_PATH=str(action),
                         GITHUB_OUTPUT=str(output), GITHUB_STEP_SUMMARY=str(summary)))
            return proc, output.read_text(), summary.read_text()

    def test_real_cli_decisions_and_no_counts_financial_data(self):
        for candidate, status, decision, blocked in [
                ("base.jsonl", 0, "pass", 0),
                ("candidate.jsonl", 1, "blocked", 1),
                ("missing-private-marker.jsonl", 2, "invalid", None)]:
            with self.subTest(decision=decision):
                p, outputs, summary = self.run_action(candidate)
                self.assertEqual(p.returncode, status)
                self.assertIn(f"decision={decision}\n", outputs)
                if blocked is not None:
                    self.assertIn(f"accounts-blocked={blocked}\n", outputs)
                else:
                    self.assertEqual(outputs, "decision=invalid\n")
                self.assertNotIn("$", summary)
                self.assertNotIn("private-marker", p.stderr + p.stdout + outputs + summary)

    def test_inconsistent_or_corrupt_summary_is_execution_error(self):
        valid = dict(schema_version=1, decision="pass", accounts_checked=1, accounts_blocked=0,
                     accounts_by_reason=dict(quality=0, margin=0, cost_per_success_growth=0))
        cases = [
            (None, 0),
            (None, 1),
            (valid, 1),
            (dict(valid, schema_version=2), 0),
            (dict(valid, decision="pass\nprivate-marker=1"), 0),
            (dict(valid, accounts_checked=True), 0),
            (dict(valid, accounts_checked="1\nprivate-marker"), 0),
            (dict(valid, accounts_blocked=2), 0),
            (dict(valid, accounts_by_reason={"private-marker": 0}), 0),
            (valid, 5),
        ]
        for report, status in cases:
            with self.subTest(report=report, status=status):
                p, outputs, summary = self.run_action(report=report, producer_status=status)
                self.assertEqual(p.returncode, 3)
                self.assertEqual(outputs, "")
                self.assertEqual(summary, "")
                self.assertEqual(p.stdout, "")
                self.assertNotIn("private-marker", p.stderr)

    def test_argparse_help_is_not_a_pass(self):
        p, outputs, summary = self.run_action("--help")
        self.assertEqual((p.returncode, outputs, summary), (2, "decision=invalid\n", ""))
