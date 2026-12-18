"""Synthetic release gate comparison; see docs/RELEASE_GATE_PROTOCOL.md."""
from fractions import Fraction
import json
from marginkit import compare

ACCOUNTS = 10
TASKS = 20
POLICY = dict(rates={"cost": 1}, prices={str(i): 100 for i in range(ACCOUNTS)},
              margin_bp=5000, quality_bp=8000, growth_bp=1000)

def workload(kind, target):
    for a in range(ACCOUNTS):
        for t in range(TASKS):
            cost, ok = 20, True
            if kind == "boundary":
                cost = 22
            elif kind == "global":
                cost = 23
            elif a == target:
                cost = {"growth": 40, "margin": 60, "improvement": 18}.get(kind, 20)
                ok = not (kind == "quality" and t < 5)
            yield dict(account=str(a), task=str(t), ok=ok, events=[["e", "cost", cost]])

def totals(rows):
    return sum(r["events"][0][2] for r in rows), sum(r["ok"] for r in rows), len(rows)

def blocked(before, after):
    old_cost, old_wins, _ = totals(before)
    cost, wins, count = totals(after)
    return (not wins or Fraction(wins, count) < Fraction(4, 5)
            or Fraction(cost, 100*wins) > Fraction(1, 2)
            or (old_wins and Fraction(cost, wins) > Fraction(old_cost, old_wins)*Fraction(11, 10)))

def run():
    base = list(workload("unchanged", 0))
    results = []
    for kind in ("unchanged", "boundary", "global", "growth", "margin", "quality", "improvement"):
        for target in range(ACCOUNTS if kind in ("growth", "margin", "quality", "improvement") else 1):
            candidate = list(workload(kind, target))
            expected = any(blocked([r for r in base if r["account"] == str(a)],
                                   [r for r in candidate if r["account"] == str(a)])
                           for a in range(ACCOUNTS))
            report = compare(base, candidate, POLICY)
            actual = any(r["failures"] for r in report.values())
            pooled = blocked(base, candidate)
            results.append(dict(case=kind, target=target, expected=expected,
                                marginkit=actual, pooled=bool(pooled)))
    scores = {}
    for method in ("marginkit", "pooled"):
        scores[method] = {name: sum(r["expected"] == truth and r[method] == pred for r in results)
                          for name, truth, pred in (("TP", True, True), ("TN", False, False),
                                                    ("FP", False, True), ("FN", True, False))}
    return dict(scores=scores, cases=results)

if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2))
    if result["scores"]["marginkit"]["FP"] or result["scores"]["marginkit"]["FN"]:
        raise SystemExit(1)
