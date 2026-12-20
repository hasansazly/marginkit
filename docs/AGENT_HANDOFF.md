# MarginKit engineering handoff

The public beta is still [v0.5.0](https://github.com/hasansazly/marginkit/releases/tag/v0.5.0).
The tested 0.5.1rc1 candidate was merged in [PR #7](https://github.com/hasansazly/marginkit/pull/7)
at `ae6788fcf3e76f39cc3ed55c5c1f4a6ca65a7687`, with owner approval for the
merge only. No new package was published. PR #2 remains separate because its
memory savings came with a runtime cost.

## Verified evidence

- Python 3.10–3.14 clean wheel installs and the release-gate and package
  checks ran on the combined candidate; the CI links and wheel digest live in PR #7.
- Synthetic pooled comparison: 31 vs 11 detected regressions, with 12 clean
  controls. This is not a named competitor comparison.
- Provider pricing parity with pinned LiteLLM: 1,000 paired fixtures.
- Recorded OpenHands replay: MarginKit and Promptfoo agreed on all 24
  decisions. The [CLI timing run](BENCHMARK_CLI_PROTOCOL.md) measured 75.3 ms
  versus 3,326.9 ms median for one preinstalled invocation on the same runner.
  The reports differ; this is a narrow CLI latency result, not a general win.

## Integration review

Combine #8, #9 and #10 on an isolated branch; #2 remains excluded. The synthetic ten-workspace example and saved Promptfoo export adapter are from #9; contributor, security and release checklist docs are from #10. Individual checks do not establish combined-tree correctness. Run `python3 -m unittest`, the existing release-gate and clean-wheel workflows, and review the demo instructions in `examples/PROMPTFOO.md`. Do not rerun the timing experiment or publish without approval. Actual customer demand remains unverified.
