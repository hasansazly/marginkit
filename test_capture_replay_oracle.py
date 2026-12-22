"""End-to-end synthetic oracle: capture -> gate -> invoice audit -> history.

See docs/CAPTURE_REPLAY_ORACLE.md for the fixed fixture and arithmetic.
"""
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from margin_capture import Trace

ROOT = Path(__file__).resolve().parent

# Fixed synthetic rates, not a current provider price list.
POLICY = {
    "rates": {
        "openai/m/input": 10, "openai/m/cached": 1, "openai/m/output": 20,
        "anthropic/m/input": 10, "anthropic/m/cached": 1,
        "anthropic/m/output": 20, "anthropic/m/write5m": 12,
        "anthropic/m/write1h": 20, "tool": 1,
    },
    "prices": {"alpha": 10000, "beta": 100000},
    "margin_bp": 8000, "quality_bp": 5000, "growth_bp": 1000,
}
INVOICE = {
    "openai/m/input": 600, "openai/m/cached": 20, "openai/m/output": 200,
    "anthropic/m/input": 200, "anthropic/m/cached": 80, "anthropic/m/output": 200,
    "anthropic/m/write5m": 60, "anthropic/m/write1h": 60, "tool": 10030,
}
ANTHROPIC = {
    "id": "retry", "model": "m", "usage": {
        "input_tokens": 20, "output_tokens": 10, "cache_read_input_tokens": 80,
        "cache_creation_input_tokens": 8, "cache_creation": {
            "ephemeral_5m_input_tokens": 5, "ephemeral_1h_input_tokens": 3,
        },
    },
    "content": "private fixture payload",
}


def fixture(candidate):
    stream = io.StringIO()
    t = Trace("alpha", "pass")
    # Exercise the chat-completions and responses input shapes with equivalent
    # canonical capture. The proposed run has fewer total input tokens but
    # more uncached tokens, which costs more at these rates.
    usage = ({"input_tokens": 80, "output_tokens": 10,
              "input_tokens_details": {"cached_tokens": 20}}
             if candidate else
             {"prompt_tokens": 100, "completion_tokens": 10,
              "prompt_tokens_details": {"cached_tokens": 80}})
    response = {"id": "response", "model": "m", "usage": usage,
                "output": "private fixture payload"}
    t.record("openai", response)
    t.record("openai", response)  # exact delivery duplicate
    t.write(stream, ok=True)

    t = Trace("alpha", "fail")
    t.tool("tool-event", "tool", 30)
    t.tool("tool-event", "tool", 30)
    if candidate:
        t.record("anthropic", ANTHROPIC)  # retry on a task that still failed
        t.record("anthropic", ANTHROPIC)
    t.write(stream, ok=False)

    t = Trace("beta", "pass")
    # ID reused across tasks: deduplication is per task, not global.
    t.tool("tool-event", "tool", 10000)
    t.write(stream, ok=True)
    return stream.getvalue()


class CaptureReplayOracle(unittest.TestCase):
    def test_cross_entrypoint_release_and_invoice_oracle(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            policy = path / "policy.json"
            base, candidate = path / "before.jsonl", path / "after.jsonl"
            invoice = path / "invoice.json"
            db = path / "history.sqlite"
            policy.write_text(json.dumps(POLICY), encoding="utf8")
            base.write_text(fixture(False), encoding="utf8")
            candidate.write_text(fixture(True), encoding="utf8")
            self.assertNotIn("private fixture payload", base.read_text(encoding="utf8"))
            self.assertNotIn("private fixture payload", candidate.read_text(encoding="utf8"))

            def cli(script, code, *args):
                run = subprocess.run([sys.executable, str(ROOT / script),
                                      *map(str, args)], text=True, capture_output=True,
                                     cwd=path, check=False)
                self.assertEqual(run.returncode, code, run.stderr)
                return json.loads(run.stdout) if run.stdout else None

            control = cli("marginkit.py", 0, policy, base, base)
            report = cli("marginkit.py", 1, policy, base, candidate)
            # Independent constants: baseline 480 + 30; candidate 820 + 600 + 30.
            self.assertEqual(control["alpha"]["candidate"]["cost"], 510)
            self.assertEqual(report["alpha"]["base"]["cost"], 510)
            self.assertEqual(report["alpha"]["candidate"]["cost"], 1450)
            self.assertEqual(report["alpha"]["candidate"]["wins"], 1)
            self.assertEqual(report["alpha"]["candidate"]["margin_bp"], 8550)
            self.assertEqual(report["alpha"]["failures"], ["cost per success growth"])
            self.assertEqual(report["alpha"]["task_drivers"], [
                {"task": "fail", "cost_change": 600, "previously_ok": False, "ok": False},
                {"task": "pass", "cost_change": 340, "previously_ok": True, "ok": True},
            ])
            self.assertEqual(report["beta"]["base"]["cost"], 10000)
            self.assertEqual(report["beta"]["candidate"]["cost"], 10000)
            self.assertEqual(report["beta"]["failures"], [])
            # Same two global successes; the pooled growth stays below 10%.
            self.assertLess(11450 * 10, 10510 * 11)

            invoice.write_text(json.dumps(INVOICE), encoding="utf8")
            audit = cli("margin_audit.py", 0, policy, candidate, invoice)
            self.assertEqual(audit, {
                m: {"billed": n, "estimated": n, "difference": 0, "status": "matched"}
                for m, n in INVOICE.items()
            })
            self.assertEqual(sum(INVOICE.values()), 11450)

            # Same invoice grand total, wrong cache-write categories. The
            # independent per-meter oracle must catch the offsetting error.
            offset = dict(INVOICE, **{"anthropic/m/write5m": 59,
                                     "anthropic/m/write1h": 61})
            self.assertEqual(sum(offset.values()), sum(INVOICE.values()))
            invoice.write_text(json.dumps(offset), encoding="utf8")
            audit = cli("margin_audit.py", 1, policy, candidate, invoice)
            self.assertEqual({k: v["difference"] for k, v in audit.items()
                              if v["status"] != "matched"},
                             {"anthropic/m/write5m": -1, "anthropic/m/write1h": 1})

            cli("margin_history.py", 0, db, "save", "before", policy, base)
            cli("margin_history.py", 0, db, "save", "after", policy, candidate)
            self.assertEqual(cli("margin_history.py", 1, db, "compare", "before", "after"),
                             report)
