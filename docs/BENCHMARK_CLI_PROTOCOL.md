# Offline CLI latency comparison

**Question:** On the same machine and 499 matched OpenHands task pairs used in
the recorded replay, how long does it take each preinstalled command to
produce one candidate decision with an equivalent 10% cost-growth policy?

1. Use the pinned sidecars from [the recorded replay](BENCHMARK_OPENHANDS.md);
   preserve success labels, the 12 groups, and the 11 expected blocks.
2. Materialize both sets of inputs in one shared preparation step. Record
   preparation time separately; it includes MarginKit's initial control
   and candidate comparisons and is not an estimate of neutral ETL cost.
3. Use the built-in MarginKit policy and Promptfoo 0.126.0's Echo provider
   with the existing equivalent integer custom assertion. Request no cached or persistent eval results; disable
   telemetry and sharing. Use a candidate-only Promptfoo
   configuration so both tools launch once per trial.
4. Verify both clean controls and both exact candidate verdicts. Expect the
   candidate commands to exit 1 (MarginKit) and 100 (Promptfoo).
5. Use ten fresh-process paired trials after two warm-ups per tool. Alternate
   which tool runs first each pair. Measure wall time from subprocess launch
   through output capture. Check output after stopping the clock.
6. Report all trials, median, min/max range and each report's byte size.
   Do not generalize to the engines' algorithms, model quality, whole
   workflows, scaling, or machine-independent performance. Python and Node
   startup and different report schemas are included. Installation, shared
   preprocessing, and the parent verifier are excluded. These are warm
   filesystem trials, not cold hardware or OS boots.

## Measured run

On one Linux x86-64 AMD EPYC runner (CPython 3.12.16, Node 24.24.0),
both tools passed all control decisions and blocked the same 11 groups on
every candidate trial. The measured preinstalled CLI workflow was:

| Command | Median | Trial range | Candidate JSON report |
| --- | ---: | ---: | ---: |
| MarginKit | 75.3 ms | 63.8–148.7 ms | 22,941 bytes |
| Promptfoo 0.126.0 | 3,326.9 ms | 2,624.1–4,765.8 ms | 112,254–112,261 bytes |

MarginKit used about **1/44 of the wall-clock time for this specific fresh
process invocation**, not 44× better model or algorithm performance.
Promptfoo generated a larger, different report, and its initialization
includes a local database even with no saved eval requested. Neither tool
called a model. The shared prepare took 30.1 ms and the candidate/control
config split took 0.4 ms; neither was charged to the timed commands.
[Raw measurements](BENCHMARK_CLI_RESULTS.json) include the single clean run,
the excluded warm-ups, input hashes and the observed npm lock digest. The
lock is not distributed; transitive npm versions can differ on a reinstall.
No timing CI gate treats this one runner as a performance guarantee.

### Reproduce

Download the pinned baseline and candidate sidecars as in the
[OpenHands replay](BENCHMARK_OPENHANDS.md) and install the pinned Promptfoo
version. From the MarginKit checkout:

```sh
python3 benchmark_cli.py replay-inputs/Kimi-K2.5.json replay-inputs/Kimi-K2.6.json \
  --promptfoo replay-tools/node_modules/.bin/promptfoo
```
