# MarginKit 0.3.0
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

## Install from a checkout
Run `python3 -m pip install .` inside the cloned repository, then use `marginkit policy.json base.jsonl candidate.jsonl`.

## Recorded text usage
Instead of manually computing token events, include a calls array with the final response ID, model, provider and usage. Keep account, task and ok from your own evaluator.

```json
{"account":"demo","task":"1","ok":true,"calls":[{"provider":"openai","model":"m","id":"r","usage":{"input_tokens":100,"input_tokens_details":{"cached_tokens":80},"output_tokens":10}}]}
```

Set rates for openai/m/input, openai/m/cached and openai/m/output in billionths of a dollar per token. Replace m with the exact recorded model. OpenAI Responses input includes cached tokens. Anthropic Messages reports them separately. For anthropic use the same meter suffixes plus write5m and write1h for cache creation. See test_usage.py for both formats. Supply explicit read and write counts for Anthropic and the TTL breakdown for writes. Missing required data fails closed.

Use final text usage only. Streaming deltas, multimodal pricing, service tiers and automatic tool fee extraction are unsupported. Add separate tool charges under events with simple IDs. Never duplicate model charges there. Response IDs must be unique per task except for exact redelivery. No API keys or prompts are needed.

## Review a release locally

Use a fresh virtual environment. The PyPI name marginkit belongs to a separate listing. Install this project from source or use the marginkit-agent-ci wheel from a verified main branch run.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
marginkit policy.json base.jsonl candidate.jsonl --html review.html --summary review.md
```

The demo deliberately returns 1. Open review.html locally to search accounts, filter failures and inspect cost drivers. Reports require new filenames. The HTML and JSON include identifiers. The Markdown summary only contains totals and failure counts.

## Check a pull request

After your evaluation step produces both traces, add this step to a Linux job with Python 3.10+ and read-only permissions. Keep policy and baseline under trusted control. Protect the resulting check in branch rules if you want to block merges.

```yaml
- uses: hasansazly/marginkit@80377f425ce985d904fbe9e3acd1d9c901502c4d
  with:
    policy: policy.json
    baseline: base.jsonl
    candidate: candidate.jsonl
```

## Evidence and limitations

[External comparison](https://github.com/hasansazly/marginkit/actions/runs/50222270448) used the five recorded usage examples from [OpenAI Prompt Caching 101](https://github.com/openai/openai-cookbook/blob/main/examples/Prompt_Caching101.ipynb). The notebook blob ID is recorded in parity.py. We normalized Chat Completions counters to Responses fields and applied fixed historical text rates. All amounts below are billionths of a dollar.

| Input | Cached subset | Output | Expected | MarginKit | LiteLLM 1.80.11 |
|---:|---:|---:|---:|---:|---:|
|1079|0|17|172050|172050|172050|
|1136|1024|64|132000|132000|132000|
|1548|0|65|4520000|4520000|4520000|
|1548|1280|86|3130000|3130000|3130000|
|1548|0|29|4160000|4160000|4160000|

Run python parity.py for local checks. The External cost parity workflow runs both engines. This sample establishes agreement on text pricing only. It says nothing about relative speed, real customer margins or provider invoices.

## Distribution

Each successful package job uploads a wheel, source archive and sample report for download. For PyPI, configure a trusted publisher for marginkit-agent-ci, owner hasansazly, repository marginkit, workflow publish.yml and environment pypi. Verify name availability and protect the environment with a reviewer before manually running Publish approved release on main. The workflow uses short-lived identity credentials.
