# Cross-entrypoint accounting oracle

Run the deterministic, dependency-free integration test:

```sh
python -m unittest -v test_capture_replay_oracle
```

This is a synthetic correctness test, not a performance or competitive
benchmark. It complements the direct-task accounting oracle and the provider
cost-parity benchmark by exercising a full sequence through metadata capture,
the release-check CLI, invoice-reconciliation CLI, and snapshot replay CLI.
No SDKs, provider requests, customer data or actual invoices are needed.

Fixed synthetic rates (nanodollars per unit) are 10 for uncached input, 1
for cached input, 20 for output, 12 and 20 for short/long Anthropic cache
writes, and 1 for the tool meter. All quantities are declared before running
the code. The baseline includes two successes across three tasks, one for
each account. Candidate outcomes are identical:

| Account/task | Baseline cost | Candidate cost | Derivation |
| --- | ---: | ---: | --- |
| alpha/pass | 480 | 820 | Baseline: 20×10 + 80×1 + 10×20. Candidate: 60×10 + 20×1 + 10×20. |
| alpha/fail | 30 | 630 | Tool: 30. Candidate retry adds 20×10 + 80×1 + 10×20 + 5×12 + 3×20. |
| beta/pass | 10,000 | 10,000 | Unchanged tool quantity. |
| Pooled | 10,510 | 11,450 | All charges, including failed tasks. |

Alpha cost per success rises from 510 to 1,450; the pooled increase is
less than 10% because beta is unchanged. At a fixed 10% growth limit,
50% minimum success rate and 80% minimum margin, alpha is blocked by the
growth rule alone; beta passes. Revenue is 10,000 and 100,000 respectively,
so candidate alpha margin is 85.50%. The independent invoice fixture checks
all nine active meters. A second invoice moves one unit of cost between
the cache-write categories without changing the grand total; both meter
variances must be reported.

The fixture includes duplicate deliveries that must not be charged twice,
the same tool ID reused in different tasks (must charge both), two OpenAI
usage shapes, a failed charged retry with distinct Anthropic cache durations,
and private response payloads that must not survive capture. The saved
snapshots must replay the exact release report and block exit status.

This covers one end-to-end combination and independently calculated results.
It does not validate actual provider rates, live billing events, invoice
period matching, heterogeneous SDK versions, or customer adoption.
