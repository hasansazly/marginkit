# MarginKit engineering handoff

The public GitHub beta is [v0.5.0](https://github.com/hasansazly/marginkit/releases/tag/v0.5.0)
at `c9b1795188cc538eb17e2de96cac92c502031926`. Its published wheel
installed in a clean virtual environment; a passing CLI example, a
deliberately blocked example and snapshot replay behaved as documented.
This supersedes the pre-release status in the original engineering plan branch.

This branch bounds task drivers and adds a reproducible self-comparison
against v0.5.0. See [benchmark results](BENCHMARK_DRIVERS.md). It does not
claim a competitive win.

Next:
1. Extend token-cost parity to a mutually supported mixed-provider workload,
   pin both versions and rates, and report any unsupported cases explicitly.
2. Use a sanitized real workload to reconcile captured usage and invoices.
   Synthetic fixtures are not production evidence.
3. Prepare a separately reviewed PyPI Trusted Publishing workflow. An owner
   must configure the publisher before any upload. Do not use the unrelated
   `marginkit` PyPI name or publish without the appropriate authorization.
