"""Cross-check streaming comparison against a closed-form ledger."""
from time import perf_counter
from marginkit import compare

N = 1000
P = dict(rates=dict(input=37, cached=7, tool=10001),
         prices={str(i): 1000000 for i in range(100)},
         margin_bp=5000, quality_bp=8000, growth_bp=1000)


def workload(changed):
    for i in range(100):
        for j in range(N):
            events = [["x", "input", j], ["y", "cached", N-j], ["z", "tool", 1]]
            events += events[:]
            if j % 5 == 0:
                events.append(["retry", "tool", 1])
            if changed and i == 99:
                events.append(["loop", "tool", 60])
            yield dict(account=str(i), task=str(j), ok=j % 10 != 0, events=events)


if __name__ == "__main__":
    start = perf_counter()
    report = compare(workload(False), workload(True), P)
    elapsed = perf_counter() - start
    expected = 37*499500 + 7*500500 + 1200*10001
    for i in range(100):
        item = report[str(i)]
        assert item["base"]["cost"] == expected
        assert item["candidate"]["cost"] == expected + (600060000 if i == 99 else 0)
        assert item["candidate"]["revenue"] == 900000000
        assert item["failures"] == (["margin", "cost per success growth"] if i == 99 else [])
    print(f"100 accounts, 100000 pairs, 1241000 event records in {elapsed:.3f}s")
    print("All totals matched. Flagged only account 99.")
