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

## Release preparation

PR #11 integrated the timing harness, saved-export example, and contribution
and release guides. Its exact tested tree is on main at
`160ba9fba8acf839a7c26f039cf2776676771e83`. The 0.5.1 release proposal adds
differential ledger checks, exact boundary tests and a single checksummed
wheel/source-distribution artifact. Wait for combined CI and record the
candidate commit and hashes before asking for separate release approval.
Do not use the old 0.5.0 publisher. No private workload was accessed.
