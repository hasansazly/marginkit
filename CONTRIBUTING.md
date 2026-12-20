# Contributing to MarginKit

For ordinary bugs, open a GitHub issue with the MarginKit version or commit,
Python version, exact command, expected and actual exit codes, and the smallest
synthetic policy and trace pair that still reproduces the behavior. Include the
hand calculation if the bug concerns cost, quality, or margin. For suspected
vulnerabilities or data exposure, see [Security](SECURITY.md) instead.

Build a synthetic reproduction from scratch when possible. To preserve a bug,
keep the pattern (matched task IDs, repeated events, retries, billing units,
and quality labels), not the actual account names, identifiers, rates, prompts,
responses, keys, or invoices. Re-run the sanitized case before sharing it.
Do not attach raw exports, SQLite history, full reports, production logs, or
files containing real customer data. Pseudonyms alone do not make a trace safe.

From the repository root, run:

```sh
python -m unittest discover -v
python benchmark_release_gate.py
```

Add a regression test for a behavior change. Keep the runtime offline and
dependency-free. For CLI or packaging changes, run the
[clean wheel smoke test](docs/WHEEL_SMOKE.md). Describe any tests you did not
run; for a benchmark change, include the exact command, comparison scope,
versions, and limitations.

Maintainers: use the [release checklist](docs/RELEASE_CHECKLIST.md) before
publishing a new version.
