# Dense-regression memory benchmark

MarginKit shows the ten largest task drivers per account. The beta builds a
list containing every changed task before selecting ten. This branch retains at
most ten eligible tasks per account during ranking. It does not change pricing,
release decisions, ranking or tie breaks, and still holds matched workloads in
memory.

## Reproduce

Run on Linux from the candidate checkout. Each invocation is a fresh process.
Both revisions receive the same 400,000 task pairs. Exactly one billed tool
charge per task rises by 1–11 units in the candidate. The runner verifies the
independently calculated totals, release decision and expected ten tasks, then
hashes the complete report to check for changes beyond those assertions.

```sh
git worktree add --detach /tmp/marginkit-v050 v0.5.0
for run in 1 2 3 4 5; do
  if [ $((run % 2)) -eq 1 ]; then
    python3 benchmark_drivers.py /tmp/marginkit-v050
    python3 benchmark_drivers.py .
  else
    python3 benchmark_drivers.py .
    python3 benchmark_drivers.py /tmp/marginkit-v050
  fi
done
```

## Measured results

Linux x86_64 cloud VM, Intel Xeon Platinum 8573C, CPython 3.12.16.
The baseline is v0.5.0 (`c9b1795188cc538eb17e2de96cac92c502031926`).
Peak RSS measures the whole process. Wall time covers comparison and report
construction, including generated input but excluding parsing JSONL, report
serialization and process startup.

| Trial | v0.5.0 RSS (KiB) | Candidate RSS (KiB) | v0.5.0 (s) | Candidate (s) |
| --- | ---: | ---: | ---: | ---: |
| 1 | 242892 | 210476 | 2.6122 | 2.9728 |
| 2 | 241856 | 210468 | 2.9815 | 3.2653 |
| 3 | 241712 | 210596 | 3.8756 | 4.8042 |
| 4 | 241944 | 210460 | 4.3784 | 4.1566 |
| 5 | 241816 | 210456 | 2.9839 | 3.5807 |
| Median | 241856 | 210468 | 2.9839 | 3.5807 |

Median peak RSS fell **13.0%** (about 31 MiB). Median elapsed time was
**20.0% higher** in these trials; this is a memory improvement, not a speed
claim. Every run produced the same report hash:
`029eda03c6791471908d7587567ed12eb2aec055a3ed2d67ae996cd4c64fca71`.

This is a synthetic dense-change workload, not a production trace or a
head-to-head comparison with another project. The separate LiteLLM parity
exercise compares arithmetic for five recorded token examples; it does not
measure end-to-end feature or performance superiority.
