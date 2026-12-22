# MarginKit engineering handoff

[MarginKit v0.5.1](https://github.com/hasansazly/marginkit/releases/tag/v0.5.1)
is the public GitHub release. The tag resolves to
`9f78885da540b5efc8cfd5f16aceab27fbc6cfb2` (PR #12).
The public files were downloaded and verified against the approved checksums;
the wheel installed and ran in a fresh environment. Nothing was uploaded to
PyPI. v0.5.0 remains available as the original beta.

## Release evidence

- PR #12's GitHub checks passed: 48 unit tests, including 384 fixed-seed
  differential workloads, the release gate and package checks, and clean
  wheel installs on CPython 3.10–3.14.
- Synthetic pooled comparison: 31 vs 11 detected regressions, with 12 clean
  controls. This is not a named-competitor comparison.
- Provider pricing parity with pinned LiteLLM: 1,000 paired fixtures.
- Recorded OpenHands replay: MarginKit and Promptfoo agreed on all 24
  decisions. The [CLI timing run](BENCHMARK_CLI_PROTOCOL.md) measured 75.3 ms
  versus 3,326.9 ms median for one preinstalled invocation on the same runner.
  The reports differ; this is a narrow CLI latency result, not a general win.
- PR #11 integrated the benchmark, synthetic ten-workspace demo, saved
  Promptfoo export adapter, and contributor and release guidance. PR #2
  remains separate because its memory savings came with a runtime cost.

Follow the [README quickstart](../README.md#quickstart-v051) to try the released
wheel. A real customer pilot is still unverified and is separate from shipping.
For future releases, use the [release checklist](RELEASE_CHECKLIST.md) and
obtain owner approval for the exact version, source and files.

## December 22 swarm candidate (unreleased)

Starting base: `cb2405a20cdc463c7ca1b7d01d089f9f712df854` (public main
after PR #13). Independent local checks found and fixed zero-usage rejection,
unsafe POSIX report creation, extreme margin rendering, malformed identifiers,
and mismatched recorded Promptfoo test contracts. A new
[capture/replay oracle](CAPTURE_REPLAY_ORACLE.md) tests the three
entrypoints and metadata capture end to end. The quickstart clarifies expected
exit codes, repeat-run report naming, and privacy; PowerShell instructions have
not been tested on native Windows.

The public v0.5.1 release remains unchanged. Structured CI outputs under
draft PR #14 remain a separate proposal; do not combine or merge without
testing the exact proposed combined tree. An outside user's real workload
remains the next adoption milestone.
