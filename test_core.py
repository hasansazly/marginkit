import unittest
from marginkit import compare, decode

P = dict(rates={"x": 1}, prices={"a": 100}, margin_bp=5000, quality_bp=5000, growth_bp=0)


def row(cost=50, ok=True, task="1"):
    return dict(account="a", task=task, ok=ok, events=[["1", "x", cost]])


def check(*rows):
    return compare(rows, rows, P)["a"]


class TestCore(unittest.TestCase):
    def test_equality(self):
        self.assertEqual(check(row())["failures"], [])

    def test_failure_cost(self):
        self.assertEqual(check(row(), row(1, False, "2"))["failures"], ["margin"])

    def test_zero(self):
        self.assertEqual(check(row(ok=False))["failures"], ["quality", "margin"])

    def test_invalid(self):
        for cost in [-1, True, 0.1, None]:
            with self.assertRaises(ValueError):
                check(row(cost))

    def test_duplicates(self):
        r = row()
        r["events"] *= 2
        self.assertEqual(check(r)["candidate"]["cost"], 50)
        r["events"].append(["1", "x", 5])
        with self.assertRaises(ValueError):
            check(r)

    def test_missing(self):
        with self.assertRaises(ValueError):
            compare([row()], [row(task="2")], P)

    def test_precision(self):
        n = 10**25
        result = compare([row(n)], [row(n+1)], P)
        self.assertIn("cost per success growth", result["a"]["failures"])

    def test_keys(self):
        with self.assertRaises(ValueError):
            decode('{"ok":true,"ok":false}')

    def test_unknown(self):
        with self.assertRaises(KeyError):
            compare([row()], [row()], dict(P, rates={}))

    def test_duplicate_task(self):
        with self.assertRaises(ValueError):
            check(row(), row())

    def test_top_task_drivers_match_full_sort_per_account(self):
        policy = dict(P, prices={"a": 100, "b": 100})
        base, candidate = [], []
        for account in ("a", "b"):
            for i in range(32):
                base.append(dict(row(20, task=f"{i:02}"), account=account))
                delta = (i % 4 if account == "a" else i % 7) - 2
                candidate.append(dict(row(20 + delta, i % 3 != 0, f"{i:02}"),
                                      account=account))
        report = compare(base, reversed(candidate), policy)
        for account in policy["prices"]:
            expected = sorted(
                (after["events"][0][2] - before["events"][0][2],
                 before["task"], before["ok"], after["ok"])
                for before, after in zip(base, candidate)
                if before["account"] == account and
                (after["events"][0][2] > before["events"][0][2] or not after["ok"])
            )[-10:][::-1]
            self.assertEqual(report[account]["task_drivers"], [
                dict(task=t, cost_change=d, previously_ok=was_ok, ok=ok)
                for d, t, was_ok, ok in expected
            ])
