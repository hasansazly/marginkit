"""Replay paired public OpenHands cost/outcome sidecars without model calls."""
import argparse
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_EVEN
from hashlib import sha256
import json
from pathlib import Path

from marginkit import compare

NANO_USD = 10**9
GROWTH_BP = 1000
REVENUE_PER_SUCCESS = 1_000_000 * NANO_USD


def load(path):
    return json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal)


def units(cost):
    if type(cost) not in (Decimal, int) or cost < 0:
        raise ValueError(f"invalid recorded cost: {cost!r}")
    return int((Decimal(cost) * NANO_USD).to_integral_value(rounding=ROUND_HALF_EVEN))


def pair(baseline, candidate):
    if baseline.keys() != candidate.keys():
        raise ValueError("benchmark files must have identical task IDs")
    groups = defaultdict(list)
    omitted = []
    for task in sorted(baseline):
        account, marker, suffix = task.partition("__")
        if not account or not marker or not suffix:
            raise ValueError(f"invalid task ID: {task!r}")
        left, right = baseline[task], candidate[task]
        if left["resolved"] is None or right["resolved"] is None:
            omitted.append(task)
            continue
        if any(type(row["resolved"]) is not bool for row in (left, right)):
            raise ValueError(f"expected boolean outcome for {task}")
        groups[account].append((task, left["resolved"], units(left["cost"]),
                                right["resolved"], units(right["cost"])))
    if not groups:
        raise ValueError("no matched, labeled tasks")
    return groups, omitted


def traces(grouped, control):
    for account, tasks in sorted(grouped.items()):
        for task, was_ok, old, ok, new in tasks:
            yield (dict(account=account, task=task, ok=was_ok, events=[["bill", "usd_nano", old]]),
                   dict(account=account, task=task, ok=was_ok if control else ok,
                        events=[["bill", "usd_nano", old if control else new]]))


def summary(rows):
    cost = sum(row["events"][0][2] for row in rows)
    wins = sum(row["ok"] for row in rows)
    return dict(cost_nano_usd=cost, solves=wins, tasks=len(rows))


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def replay(baseline, candidate, out):
    groups, omitted = pair(load(baseline), load(candidate))
    out.mkdir(parents=True, exist_ok=False)
    policy = dict(rates={"usd_nano": 1}, prices=dict.fromkeys(groups, REVENUE_PER_SUCCESS),
                  margin_bp=0, quality_bp=0, growth_bp=GROWTH_BP)
    write_json(out / "policy.json", policy)

    judgments, tests = {}, []
    for phase in ("control", "candidate"):
        old, new = map(list, zip(*traces(groups, phase == "control")))
        for tag, rows in (("base", old), (phase, new)):
            (out / f"{tag}.jsonl").write_text(
                "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        result = compare(old, new, policy)
        judgments[phase] = {
            "base": summary(old),
            "comparison": summary(new),
            "blocked": sorted(a for a, row in result.items() if row["failures"]),
        }
        for account in sorted(groups):
            left = [r for r in old if r["account"] == account]
            right = [r for r in new if r["account"] == account]
            for rows in (left, right):
                totals = summary(rows)
                if totals["solves"] == 0 or totals["cost_nano_usd"] > REVENUE_PER_SUCCESS * totals["solves"]:
                    raise ValueError(f"non-growth gate applies to {account}; cannot compare this fixture")
            # Give the custom assertion the same unsummarized task costs and outcomes.
            brief = [[str(l["events"][0][2]), l["ok"], str(r["events"][0][2]), r["ok"]]
                     for l, r in zip(left, right)]
            tests.append(dict(vars=dict(account=account, phase=phase, tasks=json.dumps(brief),
                                        growth_bp=str(GROWTH_BP))))
    config = dict(prompts=["Offline recorded cost and outcome replay"], providers=["echo"], tests=tests,
                  defaultTest={"assert": [{"type": "javascript", "value": "file://./growth.cjs"}]},
                  sharing=False)
    write_json(out / "promptfoo.json", config)
    assertion = Path(__file__).with_name("benchmark_openhands_growth.cjs")
    (out / "growth.cjs").write_bytes(assertion.read_bytes())
    result = dict(input_sha256=[sha256(p.read_bytes()).hexdigest() for p in (baseline, candidate)],
                  omitted=omitted, cohorts=len(groups), growth_bp=GROWTH_BP,
                  marginkit=judgments)
    write_json(out / "marginkit-summary.json", result)
    return result


def verify(marginkit_result, promptfoo_result):
    source = load(marginkit_result)
    actual = {"control": {}, "candidate": {}}
    for row in load(promptfoo_result)["results"]["results"]:
        args = row["testCase"]["vars"]
        phase, account = args["phase"], args["account"]
        components = row["gradingResult"]["componentResults"]
        reason = components[0]["reason"] if len(components) == 1 else None
        expected = {"growth within limit": True, "growth exceeds limit": False}
        if (account in actual[phase] or reason not in expected
                or row["success"] is not expected[reason]
                or components[0]["pass"] is not expected[reason]):
            raise ValueError(f"duplicate case or assertion did not run: {phase}/{account}: {reason}")
        actual[phase][account] = not row["success"]
    expected_accounts = set(load(marginkit_result.with_name("policy.json"))["prices"])
    for phase, decisions in actual.items():
        blocked = sorted(a for a, decision in decisions.items() if decision)
        if set(decisions) != expected_accounts or blocked != source["marginkit"][phase]["blocked"]:
            raise ValueError(f"{phase} decisions differ or are incomplete: {decisions!r}")
    return {"agreement": sum(map(len, actual.values())),
            "blocked": {p: sorted(a for a, b in decisions.items() if b)
                        for p, decisions in actual.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prep = sub.add_parser("prepare")
    for name in ("baseline", "candidate", "output"):
        prep.add_argument(name, type=Path)
    check = sub.add_parser("verify")
    for name in ("marginkit_json", "promptfoo_json"):
        check.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.command == "prepare":
        result = replay(args.baseline, args.candidate, args.output)
    else:
        result = verify(args.marginkit_json, args.promptfoo_json)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
