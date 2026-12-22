"""Project two saved Promptfoo JSON exports into matched MarginKit ledgers."""
import argparse
from decimal import Decimal, ROUND_HALF_EVEN
import json
from pathlib import Path
import re

# This example is intentionally limited to ordinary local quality assertions.
QUALITY_TYPES = {"equals", "contains", "icontains", "is-json", "regex", "starts-with"}
SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}")
NANO = 10**9


def unique(fields):
    result = dict(fields)
    if len(fields) != len(result):
        raise ValueError("the JSON export has a duplicate object key")
    return result


def _row(row):
    response = row["response"]
    if response.get("error") or response.get("cached") is not False:
        raise ValueError("need a completed, explicitly uncached response with no errors")
    ok = row["success"]
    grade = row["gradingResult"]
    if (type(ok) is not bool or grade["pass"] is not ok or
            type(row["failureReason"]) is not int or row["failureReason"] != (0 if ok else 1)):
        raise ValueError("need an unambiguous graded outcome, not a provider failure")
    # Promptfoo repeats a normal assertion failure's explanation in row.error.
    if row.get("error") and (ok or row["error"] != grade.get("reason")):
        raise ValueError("result contains an unexpected error, not a graded failure")
    checks = grade["componentResults"]
    if (not isinstance(checks, list) or not checks or any(
            check["assertion"]["type"] not in QUALITY_TYPES or
            type(check["pass"]) is not bool for check in checks)):
        raise ValueError("only explicit supported quality assertions may decide the outcome")
    if all(check["pass"] for check in checks) is not ok:
        raise ValueError("weighted or inconsistent grading is not supported")
    cost = response["cost"]
    if (type(cost) not in (Decimal, int) or not Decimal(cost).is_finite()
            or not 0 <= cost <= 1_000_000):
        raise ValueError("need explicit finite nonnegative response cost in USD")
    metadata = row["testCase"]["metadata"]
    account, task = metadata["marginkit_account"], metadata["marginkit_case"]
    if any(not isinstance(v, str) or not SAFE_ID.fullmatch(v) for v in (account, task)):
        raise ValueError("add short pseudonymous account and case IDs to test metadata")
    units = int((Decimal(cost) * NANO).to_integral_value(rounding=ROUND_HALF_EVEN))
    return account, task, {"account": account, "task": task, "ok": ok,
                           "events": [["response", "provider_usd_nano", units]]}


def _same_contract(left, right):
    """Compare JSON values without Python's True == 1 coercion."""
    if type(left) is bool or type(right) is bool:
        return left is right
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(
            _same_contract(left[k], right[k]) for k in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            _same_contract(a, b) for a, b in zip(left, right))
    return left == right


def project(export, label, contracts=None):
    try:
        rows = export["results"]["results"]
        if not isinstance(rows, list) or not rows:
            raise ValueError("expected a nonempty results.results array")
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"{label}: expected a nonempty results.results array") from exc
    output = {}
    for position, row in enumerate(rows, 1):
        try:
            account, task, ledger = _row(row)
            key = account, task
            if key in output:
                raise ValueError("duplicate account/case pair; export exactly one variant per side")
            output[key] = ledger
            if contracts is not None:
                # Keep private test definitions only in memory. Intentionally don't
                # compare prompt/provider/response/outcome: those may be changed
                # by the candidate under evaluation.
                test = row["testCase"]
                contracts[key] = {
                    "input": {k: test[k] for k in ("vars", "assert") if k in test},
                    "quality": [check["assertion"]
                                for check in row["gradingResult"]["componentResults"]],
                }
        except (AttributeError, KeyError, TypeError, ValueError, ArithmeticError) as exc:
            # Report position and controlled text, never raw prompts, account IDs or outputs.
            detail = str(exc) if type(exc) is ValueError else "missing or invalid result fields"
            raise ValueError(f"{label}, row {position}: {detail}") from exc
    return output


def convert(before, after, output):
    def read(path):
        return json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal,
                          object_pairs_hook=unique)

    baseline_contracts, candidate_contracts = {}, {}
    baseline = project(read(before), "baseline", baseline_contracts)
    candidate = project(read(after), "candidate", candidate_contracts)
    if baseline.keys() != candidate.keys():
        raise ValueError("baseline and candidate must have identical account/case keys")
    if any(not _same_contract(baseline_contracts[key], candidate_contracts[key])
           for key in baseline):
        raise ValueError("baseline and candidate test inputs or quality assertions differ")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name, ledger in (("base", baseline), ("candidate", candidate)):
        (output / f"{name}.jsonl").write_text(
            "".join(json.dumps(ledger[key]) + "\n" for key in sorted(ledger)),
            encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("baseline", "candidate", "output_dir"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    try:
        convert(args.baseline, args.candidate, args.output_dir)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
