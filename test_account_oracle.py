"""Fixed-seed differential tests for the offline accounting contract."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from math import ceil, floor
from random import Random
import unittest

from marginkit import compare

SEED = 721903
TRIALS = 384
BPS = 10_000


def ledger(rows, rates):
    """Independent: group metered units via a set, not task/charge counters."""
    return {
        (r["account"], r["task"]): (
            r["ok"],
            Counter({m: sum(n for _, meter, n in set(map(tuple, r["events"]))
                            if meter == m) * rates[m] for m in rates}),
        )
        for r in rows
    }


def settlement(plan, wins):
    if isinstance(plan, int):
        return plan * wins
    prices = [0] * plan["included"]
    for tier in plan["tiers"]:
        prices.extend([tier["price"]] * (wins if tier["units"] is None else tier["units"]))
    return plan["fee"] + sum(prices[:wins])


def oracle(rows, account, policy):
    entries = [entry for (a, _), entry in rows.items() if a == account]
    wins = sum(ok for ok, _ in entries)
    totals = {meter: sum(spend[meter] for _, spend in entries)
              for meter in policy["rates"]}
    cost = sum(totals.values())
    revenue = settlement(policy["prices"][account], wins)
    profit = revenue - cost
    stats = dict(tasks=len(entries), wins=wins, cost=cost, revenue=revenue, profit=profit,
                 margin_bp=floor(Fraction(profit, revenue) * BPS) if revenue else None,
                 cost_per_success=floor(Fraction(cost, wins)) if wins else None)
    return stats, totals


def expected(left, right, account, policy):
    a, base_meters = oracle(left, account, policy)
    b, next_meters = oracle(right, account, policy)
    reasons = []
    if not b["wins"] or Fraction(b["wins"], b["tasks"]) < Fraction(policy["quality_bp"], BPS):
        reasons.append("quality")
    if not b["revenue"] or Fraction(b["profit"], b["revenue"]) < Fraction(policy["margin_bp"], BPS):
        reasons.append("margin")
    growth = Fraction(policy["growth_bp"], BPS)
    # With prior successes, a positive-cost zero-success candidate is unbounded.
    if a["wins"] and (
        (not b["wins"] and b["cost"] > 0)
        or (b["wins"] and Fraction(b["cost"], b["wins"]) >
            Fraction(a["cost"], a["wins"]) * (1 + growth))
    ):
        reasons.append("cost per success growth")
    headroom = 1 - Fraction(policy["margin_bp"], BPS)
    minimum = max(1, ceil(Fraction(b["cost"], 1) / headroom)) if headroom else (
        None if b["cost"] else 1)
    tasks = []
    for (owner, task), (ok, meters) in right.items():
        if owner != account:
            continue
        was_ok, before = left[owner, task]
        delta = sum(meters.values()) - sum(before.values())
        if delta > 0 or (was_ok and not ok):
            tasks.append((delta, task, was_ok, ok))
    return {
        "base": a, "candidate": b, "failures": reasons,
        "delta_by_meter": {m: next_meters[m] - base_meters[m] for m in next_meters},
        "minimum_revenue": minimum,
        "minimum_flat_price": ceil(Fraction(minimum, b["wins"])) if minimum and b["wins"] else None,
        "revenue_gap": max(0, minimum - b["revenue"]) if minimum else None,
        "task_drivers": [dict(task=t, cost_change=d, previously_ok=x, ok=y)
                         for d, t, x, y in sorted(tasks, reverse=True)[:10]],
    }


class TestAccountingOracle(unittest.TestCase):
    def check_case(self, base, candidate, policy):
        actual = compare(iter(base), iter(candidate), policy)
        left, right = (ledger(rows, policy["rates"]) for rows in (base, candidate))
        accounts = {a for a, _ in right}
        self.assertEqual(set(actual), accounts)
        for account in accounts:
            want = expected(left, right, account, policy)
            got = dict(actual[account])
            got["delta_by_meter"] = {meter: got["delta_by_meter"][meter]
                                     for meter in policy["rates"]}
            for side in ("base", "candidate"):
                got[side] = dict(got[side])
            for field in want:
                self.assertEqual(got[field], want[field], f"{account}: {field}")
        return actual

    def test_fixed_seed_ledger_differential(self):
        rng = Random(SEED)
        for trial in range(TRIALS):
            scale = (1, 2**53 + 1, 10**48 + 17)[trial % 3]
            accounts = ("alpha", "beta", "gamma")
            policy = dict(rates={"model": scale, "tool": 3, "free": 0}, prices={
                "alpha": scale * rng.randrange(0, 64),
                "beta": dict(fee=scale * rng.randrange(0, 32), included=2, tiers=[
                    dict(units=3, price=scale * 4), dict(units=4, price=scale * 2),
                    dict(units=None, price=scale)]),
                "gamma": scale * 17,
            }, margin_bp=rng.choice([0, 1, 4999, 5000, 9999, 10000]),
                quality_bp=rng.choice([0, 2500, 5000, 7500, 10000]),
                growth_bp=rng.choice([0, 1, 500, 1000, 10000, 50000]))
            base, candidate = [], []
            for account in accounts:
                for t in range(rng.choice([1, 4, 12, 17])):
                    for side in (base, candidate):
                        events = [[f"{i}", rng.choice(tuple(policy["rates"])), rng.randrange(12)]
                                  for i in range(rng.randrange(1, 7))]
                        # Exact redelivery and separate billed retries share meter/units,
                        # but only retries have a different charge ID.
                        if events and rng.randrange(2):
                            _, meter, n = events[0]
                            events.extend([events[0][:], ["retry", meter, n]])
                        rng.shuffle(events)
                        side.append(dict(account=account, task=str(t), ok=rng.randrange(4) != 0,
                                         events=events))
            rng.shuffle(base)
            rng.shuffle(candidate)
            with self.subTest(seed=SEED, trial=trial):
                before = deepcopy((base, candidate, policy))
                actual = self.check_case(base, candidate, policy)
                self.assertEqual((base, candidate, policy), before)
                reordered = [dict(row, events=list(reversed(row["events"])))
                             for row in reversed(candidate)]
                self.assertEqual(actual, compare(reversed(base), reordered, policy))

    def test_one_unit_above_or_below_large_exact_boundary(self):
        # Integer ratios differ from the limit by less than binary64 precision.
        k = 2**57 + 3
        policy = dict(rates={"m": 1}, prices={"tenant": 22 * k},
                      margin_bp=5000, quality_bp=10000, growth_bp=1000)
        def row(units):
            return [dict(account="tenant", task="a", ok=True, events=[["b", "m", units]])]
        for offset in (-1, 0, 1):
            with self.subTest(offset=offset):
                report = self.check_case(row(10*k), row(11*k+offset), policy)
                self.assertEqual(report["tenant"]["failures"],
                                 ["margin", "cost per success growth"] if offset > 0 else [])

    def test_driver_ties_and_savings_on_lost_successes(self):
        policy = dict(rates={"m": 1}, prices={"a": 1000, "b": 1000},
                      margin_bp=0, quality_bp=0, growth_bp=10000)
        def data(after):
            return [dict(account=a, task=f"{t:02}", ok=not (after and t == 0),
                         events=[["same-id", "m", (5 if t == 0 else 13) if after else 10]])
                    for a in ("a", "b") for t in range(14)]
        report = self.check_case(data(False), data(True), policy)
        self.assertEqual([d["task"] for d in report["a"]["task_drivers"]],
                         [f"{i:02}" for i in range(13, 3, -1)])
        base, candidate = data(False), data(True)
        for row in candidate:
            if row["task"] != "00":
                row["events"][0][2] = 10
        report = self.check_case(base, candidate, policy)
        self.assertEqual(report["b"]["task_drivers"],
                         [dict(task="00", cost_change=-5, previously_ok=True, ok=False)])

    def test_zero_cost_and_zero_success_paths(self):
        def rows(ok, units):
            return [dict(account="a", task="x", ok=ok, events=[["fee", "m", units]])]
        for prior, current, old_cost, new_cost in (
            (False, True, 9, 10), (True, False, 0, 0),
            (True, False, 0, 1), (True, True, 0, 1),
        ):
            for plan in (0, 20, dict(fee=5, included=1, tiers=[dict(units=None, price=2)])):
                with self.subTest(prior=prior, current=current, old_cost=old_cost,
                                  new_cost=new_cost, plan=plan):
                    policy = dict(rates={"m": 1}, prices={"a": plan}, margin_bp=10000,
                                  quality_bp=0, growth_bp=0)
                    self.check_case(rows(prior, old_cost), rows(current, new_cost), policy)
