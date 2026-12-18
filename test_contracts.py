import unittest
from random import Random
from margin_contracts import settle, simulate, target
from marginkit import compare, dashboard
from test_core import P, row

PLAN = dict(fee=20, included=2, tiers=[dict(units=2, price=7), dict(units=None, price=3)])


class Contracts(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual([settle(PLAN, i) for i in range(6)], [20,20,20,27,34,37])

    def test_invalid(self):
        for tiers in ([], [dict(units=1, price=5)], [dict(units=None, price=True)]):
            with self.assertRaises(ValueError):
                settle(dict(PLAN, tiers=tiers), 0)

    def test_order(self):
        rows = [row(1, i != 0, str(i)) for i in range(6)]
        r = compare(rows, reversed(rows), dict(P, prices={"a": PLAN}))["a"]
        self.assertEqual(r["candidate"]["revenue"], 37)
        self.assertEqual(r["candidate"]["profit"], 31)

    def test_target(self):
        self.assertEqual(target(1, 2, 9999), (10000, 5000))
        self.assertEqual(target(10, 1, 10000), (None, None))
        self.assertEqual(target(0, 0, 10000), (1, None))

    def test_oracle(self):
        rng = Random(531)
        for _ in range(10000):
            wins, included, width, a, b, fee = [rng.randrange(1, 80) for _ in range(6)]
            plan = dict(fee=fee, included=included,
                        tiers=[dict(units=width, price=a), dict(units=None, price=b)])
            expected = fee + sum(0 if i < included else a if i < included+width else b
                                 for i in range(wins))
            self.assertEqual(settle(plan, wins), expected)
            floor = rng.randrange(10000)
            revenue, price = target(expected, wins, floor)
            for total, step in [(revenue, 1), (price*wins, wins)]:
                self.assertGreaterEqual(total*(10000-floor), expected*10000)
                self.assertLess((total-step)*(10000-floor), expected*10000)

    def test_scenario_is_advisory(self):
        r = compare([row()], [row(60)], P)
        simulate(r, {"<bundle>": {"a": 120}})
        self.assertTrue(r["a"]["scenarios"]["<bundle>"]["meets_margin"])
        self.assertIn("margin", r["a"]["failures"])
        self.assertIn("&lt;bundle&gt;", dashboard(r))
        self.assertEqual(r["a"]["task_drivers"][0]["cost_change"], 10)

    def test_missing_account(self):
        with self.assertRaises(ValueError):
            simulate(compare([row()], [row()], P), {"empty": {}})
