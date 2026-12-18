"""Reconcile candidate usage against pre-tax, same-period meter totals."""
from collections import Counter
import argparse
import json
from pathlib import Path
from marginkit import aggregate, decode, label, number, require


def reconcile(rows, policy, invoice, tolerance=0):
    number(tolerance)
    require(isinstance(invoice, dict) and invoice, "expected nonempty meter totals")
    for meter, total in invoice.items():
        label(meter)
        number(total)
    _, _, costs = aggregate(rows, policy)
    observed = Counter()
    for meters in costs.values():
        observed.update(meters)
    result = {}
    for meter in sorted(observed.keys() | invoice.keys()):
        billed, estimated = invoice.get(meter), observed.get(meter)
        diff = (billed or 0) - (estimated or 0)
        if estimated is None:
            status = "untracked"
        elif billed is None:
            status = "missing_invoice_line"
        elif abs(diff) > tolerance:
            status = "variance"
        else:
            status = "matched"
        result[meter] = dict(billed=billed, estimated=estimated, difference=diff, status=status)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("policy", "trace", "invoice"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--tolerance", default=0, type=int)
    args = parser.parse_args()
    try:
        policy = decode(args.policy.read_text(encoding="utf8"))
        totals = decode(args.invoice.read_text(encoding="utf8"))
        with args.trace.open(encoding="utf8") as rows:
            result = reconcile(map(decode, rows), policy, totals, args.tolerance)
        print(json.dumps(result, indent=2))
        return int(any(x["status"] != "matched" for x in result.values()))
    except (ValueError, OSError, TypeError, KeyError, IndexError, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
