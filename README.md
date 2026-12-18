# MarginKit 0.1.0
Catch an expensive agent change before merging. Compare two recorded workloads locally by customer with Python 3.10+ and no runtime dependencies.

## Try the demo
```sh
python3 marginkit.py policy.json base.jsonl candidate.jsonl
```
Five extra searches cut margin from 97.90% to 47.90%. The command exits 1 by design. Substitute base.jsonl for candidate.jsonl to see a pass.

## Use your own evaluation
1. Export one JSON line per completed test case in each run. Match account and task strings exactly. Set ok from your evaluator. Include failed tasks.
2. List each charge as [event ID, meter name, integer units]. IDs are local to a task. Repeat the same ID for duplicate delivery and assign new IDs to billable retries. Separate cached tokens from uncached input. Use explicit zero usage for free work.
3. Set rates in integer billionths of a USD per unit and prices in the same currency units per success by account. Example prices are fictional. Use different meter names for different models. Include all delivery costs you want measured.
4. Set minimum margin, minimum success rate and maximum relative cost per success increase in basis points (100 = 1%). Use one fixed policy across runs. Zero revenue or zero successes fails. Growth is skipped when the baseline has no successes.
5. Run the command in CI after exporting both traces. Exit 0 passes, 1 blocks on policy and 2 indicates invalid input or file errors. JSON reports use integer currency units and round ratios down for display. Decisions use exact cross products. Keep customer identifiers pseudonymous in CI logs.

## Scope
This checks supplied traces. It cannot detect omitted charges or verify outcomes independently. It excludes fixed fees and tiers unless allocated upstream. It makes no live provider calls. The included Actions workflow checks the engine using fixtures. Replace the demo steps with your own trace comparison to enforce a release policy.

## Reproduce
Run python3 -m unittest and python3 benchmark.py with assertions enabled. See RESULTS.txt for one local Python 3.12 run. Timing includes generation and comparison in memory and excludes JSON decoding. Each customer has 900 wins and 100 failures. A hidden tool loop affects only the last customer. The overall margin remains above 95%. The benchmark uses arithmetic series for expected costs. It measures synthetic accounting correctness and has no external competitor scores.

## Contributing
Open an issue with a minimal anonymized failing trace, the policy and hand-calculated expectations. Include a regression test with changes. Keep the local engine independent of hosted services. Apache License 2.0.
