"""Measure dense-regression task ranking in one fresh Linux Python process."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import resource
import sys
from time import perf_counter


def workload(tasks, changed):
    for i in range(tasks):
        cost = 25 + (i % 11 + 1 if changed else 0)
        yield {"account": "demo", "task": str(i), "ok": True,
               "events": [["charge", "tool", cost]]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--tasks", type=int, default=400000)
    args = parser.parse_args()
    if sys.platform != "linux" or args.tasks < 110:
        parser.error("requires Linux and at least 110 tasks")

    sys.path.insert(0, str(args.checkout.resolve()))
    from marginkit import compare
    policy = dict(rates={"tool": 1}, prices={"demo": 100},
                  margin_bp=5000, quality_bp=5000, growth_bp=1000)
    start = perf_counter()
    report = compare(workload(args.tasks, False), workload(args.tasks, True), policy)
    seconds = perf_counter() - start
    peak_rss_kib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    full_cycles, remainder = divmod(args.tasks, 11)
    candidate_cost = 25 * args.tasks + 66 * full_cycles + remainder * (remainder + 1) // 2
    actual = report["demo"]
    expected_tasks = sorted(range(10, args.tasks, 11), key=str, reverse=True)[:10]
    expected_drivers = [dict(task=str(i), cost_change=11, previously_ok=True, ok=True)
                        for i in expected_tasks]
    if actual["task_drivers"] != expected_drivers:
        raise SystemExit("unexpected top-ten ranking")
    if (actual["base"]["cost"] != 25 * args.tasks or
            actual["candidate"]["cost"] != candidate_cost or
            actual["candidate"]["revenue"] != 100 * args.tasks or
            actual["failures"] != ["cost per success growth"]):
        raise SystemExit("unexpected accounting result")
    digest = hashlib.sha256(json.dumps(report, sort_keys=True).encode()).hexdigest()
    print(json.dumps(dict(tasks=args.tasks, seconds=round(seconds, 4),
                          peak_rss_kib=peak_rss_kib, report_sha256=digest,
                          python=platform.python_version())))


if __name__ == "__main__":
    main()
