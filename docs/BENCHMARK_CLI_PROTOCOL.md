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
   with the existing equivalent integer custom assertion. Disable cache,
   database writes, telemetry and sharing. Use a candidate-only Promptfoo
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
