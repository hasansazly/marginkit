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

## Next action

Validate a representative, sanitized customer workflow and make the
CI onboarding example as small as possible. A synthetic example can validate
the product behavior, not actual customer demand. Do not repeat the
already-approved PR #7 decision, merge other PRs, publish a package, or send
external announcements without approval.
