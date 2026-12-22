import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless


ROOT = Path(__file__).resolve().parent


class ReportSafety(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cwd = Path(self.temp.name)
        self.policy = self.cwd / "policy.json"
        self.trace = self.cwd / "trace.jsonl"
        self.policy.write_text(json.dumps(dict(
            rates={"x": 1}, prices={"a": 1}, margin_bp=0,
            quality_bp=0, growth_bp=0)), encoding="utf8")

    def write_trace(self, account="a", cost=1):
        row = dict(account=account, task="case", ok=True,
                   events=[["event", "x", cost]])
        self.trace.write_text(json.dumps(row) + "\n", encoding="utf8")

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "marginkit.py"),
                               str(self.policy), str(self.trace), str(self.trace),
                               *map(str, args)], cwd=self.cwd, capture_output=True, text=True)

    def history_cli(self, db, *args):
        return subprocess.run([sys.executable, str(ROOT / "margin_history.py"),
                               str(db), *map(str, args)], cwd=self.cwd,
                              capture_output=True, text=True)

    @skipUnless(os.name == "posix", "POSIX file modes")
    def test_reports_restrict_permissions_and_preserve_existing(self):
        self.write_trace()
        html, md = self.cwd / "review.html", self.cwd / "review.md"
        old = os.umask(0)
        try:
            result = self.cli("--html", html, "--summary", md)
            self.assertEqual(result.returncode, 0, result.stderr)
            for path in (html, md):
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            contents = html.read_bytes()
            result = self.cli("--html", html)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(html.read_bytes(), contents)
        finally:
            os.umask(old)

    @skipUnless(os.name == "posix", "POSIX file modes")
    def test_history_report_restricts_permissions(self):
        self.write_trace()
        db, html = self.cwd / "history.db", self.cwd / "history.html"
        old = os.umask(0)
        try:
            for name in ("base", "candidate"):
                result = self.history_cli(db, "save", name, self.policy, self.trace)
                self.assertEqual(result.returncode, 0, result.stderr)
            result = self.history_cli(db, "compare", "base", "candidate", "--html", html)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(stat.S_IMODE(html.stat().st_mode), 0o600)
        finally:
            os.umask(old)

    def test_extreme_integer_margin_still_produces_exact_report(self):
        self.write_trace(cost=10**350)
        html = self.cwd / "review.html"
        result = self.cli("--html", html)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr, "")
        report = json.loads(result.stdout)
        expected = (1 - 10**350) * 10000
        self.assertEqual(report["a"]["candidate"]["margin_bp"], expected)
        self.assertIn(f"-{abs(expected)//100}.00%", html.read_text(encoding="utf8"))

    def test_surrogate_identifier_rejected_before_report(self):
        self.write_trace(account="\ud800")
        html = self.cwd / "review.html"
        result = self.cli("--html", html)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("identifier must be valid Unicode", result.stderr)
        self.assertFalse(html.exists())
