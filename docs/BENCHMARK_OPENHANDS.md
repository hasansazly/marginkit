# Recorded cost per solved task: OpenHands replay

Can a release solve more tasks and still fail a cost-per-success policy?
On this recorded pair, yes. Both runs came from the OpenHands Index, not
MarginKit. We compare only recorded cost and the benchmark's outcome label.

| Run | Solved | Total recorded cost | Cost per solve |
|---|---:|---:|---:|
| Kimi K2.5 configuration | 344 / 499 | $202.74 | $0.589 |
| Kimi K2.6 configuration | 372 / 499 | $330.96 | $0.890 |

The later configuration solved 28 more tasks and cost **51.0% more per
solve**. MarginKit's 10% cost-growth gate blocked 11 of 12 repository-owner
groups; it did not block any group when replaying the baseline against itself.

This is not a controlled model comparison. The recorded suites used
different OpenHands harness versions (1.8.3 and 1.18.1). These groups stand
in for accounts; they are not customers, and the fictional per-success
price deliberately makes the margin gate nonbinding. The test compares
cost growth only. A pooled gate also blocks this pair. Recorded costs are not
invoices, and estimates for small groups should not be generalized.

## Reproduce with the pinned sidecars

From the MarginKit checkout:

```sh
mkdir -p replay-inputs
ref=3015ac612e7196f428e6e8a3948965d32d9a3331
root="https://raw.githubusercontent.com/OpenHands/openhands-index-results/$ref/results"
for model in Kimi-K2.5 Kimi-K2.6; do
  curl -fsSL "$root/$model/instance_results/swe-bench.json" > "replay-inputs/$model.json"
done
python3 benchmark_openhands.py prepare replay-inputs/Kimi-K2.5.json \
  replay-inputs/Kimi-K2.6.json replay-output
python3 marginkit.py replay-output/policy.json replay-output/base.jsonl \
  replay-output/control.jsonl
python3 marginkit.py replay-output/policy.json replay-output/base.jsonl \
  replay-output/candidate.jsonl
```

Use a new output directory. The last CLI exits 1 on purpose. The normalizer
requires matching IDs, drops one unlabeled pair (`astropy__astropy-14995`),
and rounds each recorded cost to the nearest integer billionth of a dollar.
The report includes input SHA-256 values. Neither prompts nor trajectories
are used or redistributed.

## Reproduce the comparison in Promptfoo

Promptfoo is a general eval runner. Its Echo provider makes no model calls.
We give both engines the same task-level amounts and outcome labels. A custom
JavaScript assertion implements the same per-group threshold in Promptfoo
with integer arithmetic; it is not an assertion about the Echo provider's
reported cost. MarginKit uses its built-in policy check.

```sh
npm install --prefix replay-tools --no-audit --no-fund promptfoo@0.126.0
bin="$(pwd)/replay-tools/node_modules/.bin/promptfoo"
(
  cd replay-output
  PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_DISABLE_SHARING=true \
    "$bin" eval --config promptfoo.json --no-cache --no-write --output promptfoo-result.json
)
python3 benchmark_openhands.py verify replay-output/marginkit-summary.json \
  replay-output/promptfoo-result.json
```

Promptfoo 0.126.0 exited 100 with 13 passing and 11 failing assertions and
zero errors. It agreed with MarginKit on all 24 decisions. The failing
assertions are the benchmark result, not an eval error. [The decision summary](BENCHMARK_OPENHANDS_RESULTS.json) records the input hashes and flagged cohorts. An
eval or configuration error is not a block: the verifier requires a real
assertion outcome for every cohort in both cases and then checks exact
decision agreement. No claim is made about performance or accuracy on other
policies, data sets, or runtime environments.
