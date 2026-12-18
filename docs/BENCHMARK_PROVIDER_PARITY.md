# Offline benchmark: OpenAI + Anthropic token costs

MarginKit and LiteLLM 1.80.11 both matched a separately written integer cost
calculation on **1,000 synthetic paired cases, 2,000 model calls, and zero
mismatched provider subtotals**. Each case contains one OpenAI GPT-4o
(`gpt-4o-2024-08-06`) and one Anthropic Claude 3.5 Sonnet
(`claude-3-5-sonnet-20241022`) usage record. The fixture includes uncached
input, cache reads, 5-minute and 1-hour cache writes, and output. Both engines
price equivalent token usage; the script also verifies MarginKit's total for
each combined case. Units are billionths of a US dollar.

```sh
python3 benchmark_provider_parity.py
python3 -m venv .venv
.venv/bin/python -m pip install 'litellm==1.80.11'
.venv/bin/python benchmark_provider_parity.py --litellm
```

The benchmark uses fixed historical rates and LiteLLM's bundled model-price
map, not live provider prices. Python's fixed seed is 72829; three cases are
explicit, and 997 are generated. There are no model requests. These are not
real provider invoices. The result establishes parity on this scope, not a
win in accuracy, speed, integration effort, or release gating. It does not
cover images, tools, prompt-tier pricing, routing, or live billing.

## Next release evidence

- For a release-gate comparison, feed identical baseline/candidate fixtures
  to an aggregate-only rule and a per-customer rule. Fix thresholds before
  the run. Report both missed regressions and false alarms, not just wins.
- Add a sanitized real workload that includes failed outcomes and retries,
  and reconcile its recorded usage against an invoice. Keep private input
  outside the public repository.
- Verify a fresh install on the minimum Python version and current stable
  versions. Require a runnable clean and blocked PR example before a new
  public release.
