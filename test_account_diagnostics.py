"""Isolate each gate and assert both the reported account and exact reason."""
import unittest

from marginkit import compare


ACCOUNTS = ("north", "south", "west")
POLICY = dict(rates={"cost": 1}, prices=dict.fromkeys(ACCOUNTS, 100),
              margin_bp=5000, quality_bp=8000, growth_bp=1000)


def workload(cost, target=None, changed_cost=None, failures=0):
    for account in ACCOUNTS:
        for task in range(20):
            affected = account == target
            ok = not (affected and task < failures)
            units = (changed_cost if affected else cost) if ok else 0
            yield dict(account=account, task=str(task), ok=ok, events=[["bill", "cost", units]])


class TestAccountDiagnostics(unittest.TestCase):
    def test_each_gate_reports_only_the_affected_account_and_reason(self):
        # Keep the other two thresholds satisfied in each regression.
        for reason, base_cost, new_cost, failures in (
            ("margin", 49, 51, 0),
            ("quality", 20, 20, 5),
            ("cost per success growth", 20, 23, 0),
        ):
            for account in ACCOUNTS:
                with self.subTest(reason=reason, account=account):
                    report = compare(workload(base_cost),
                                     workload(base_cost, account, new_cost, failures), POLICY)
                    actual = {a: r["failures"] for a, r in report.items()}
                    expected = {a: [reason] if a == account else [] for a in ACCOUNTS}
                    self.assertEqual(actual, expected)

    def test_exact_thresholds_do_not_trigger_any_gate(self):
        for gate, base_cost, new_cost, failures in (
            ("half margin", 49, 50, 0),
            ("80% success", 20, 20, 4),
            ("10% growth", 20, 22, 0),
        ):
            for account in ACCOUNTS:
                with self.subTest(gate=gate, account=account):
                    report = compare(workload(base_cost),
                                     workload(base_cost, account, new_cost, failures), POLICY)
                    self.assertEqual({a: r["failures"] for a, r in report.items()},
                                     {a: [] for a in ACCOUNTS})
