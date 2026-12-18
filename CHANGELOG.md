# Changelog

## 0.5.1rc1 (unpublished release candidate)

- Added an isolated Linux wheel build and installation check on CPython
  3.10–3.14, including all three commands and replay from outside the checkout.
- Added synthetic release-gate tests for exact accounts, failure reasons, and
  threshold boundaries.
- Added offline provider pricing parity and a pinned OpenHands replay, with
  results and limitations alongside reproducible instructions.
- Kept the 0.5.0 accounting engine and CLI behavior unchanged. The optional
  task-driver memory optimization stays in its own PR because it increased
  runtime in the measured scenario.

## 0.5.0 (public beta)

GitHub beta with offline workload comparison, HTML reports, snapshot replay,
invoice reconciliation, and contract simulations.
