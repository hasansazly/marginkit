# Changelog

## Unreleased

- Accept explicitly measured zero-token final responses while preserving strict usage validation.
- Create local HTML and Markdown reports with owner-only permissions on POSIX, preserve no-overwrite behavior, and render large integer margins exactly.
- Reject malformed Unicode identifiers before generating reports.
- Require unchanged recorded test inputs and assertion definitions when pairing saved Promptfoo evaluations.
- Add a cross-entrypoint synthetic accounting oracle from capture through invoice reconciliation and replay.
- Clarify setup, expected outputs, repeated runs, report privacy, and Windows PowerShell instructions.

## 0.5.1

- Added an isolated Linux wheel build and installation check on CPython
  3.10–3.14, including all three commands and replay from outside the checkout.
- Added synthetic release-gate tests for exact accounts, failure reasons, and
  threshold boundaries.
- Added offline provider pricing parity and a pinned OpenHands replay, with
  results and limitations alongside reproducible instructions.
- Added deterministic exact-arithmetic ledger checks across 384 generated workloads,
  plus fixed tests for threshold boundaries, zero-success cases and driver ties.
- Added a saved Promptfoo export example and published the narrow offline CLI
  timing methodology and raw results in the repository.
- Kept the 0.5.0 accounting engine and CLI behavior unchanged. The optional
  task-driver memory optimization stays in its own PR because it increased
  runtime in the measured scenario.

## 0.5.0 (public beta)

GitHub beta with offline workload comparison, HTML reports, snapshot replay,
invoice reconciliation, and contract simulations.
