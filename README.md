# MarginKit
Catch an expensive agent change before merging. Compare two recorded workloads locally by customer with Python 3.10+ and no runtime dependencies.

Download the newest published build from [GitHub Releases](https://github.com/hasansazly/marginkit/releases).
For this checkout, see the [verification instructions](docs/RELEASE_CANDIDATE.md)
and [changelog](CHANGELOG.md).

## Quickstart (v0.5.1)

Use Python 3.10+ in a fresh directory. Install the wheel from GitHub; the
similarly named PyPI project is unrelated. The commands below use Bash on
Linux/macOS. On Windows, see the [PowerShell quickstart](#windows-powershell-quickstart).

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install https://github.com/hasansazly/marginkit/releases/download/v0.5.1/marginkit_agent_ci-0.5.1-py3-none-any.whl
curl -fL https://github.com/hasansazly/marginkit/archive/refs/tags/v0.5.1.zip -o marginkit-v0.5.1.zip
python -m zipfile -e marginkit-v0.5.1.zip .
cd marginkit-0.5.1
```

Compare the same saved workload against itself for a clean check (exit 0).
Neither command runs the AI model:

```bash
marginkit policy.json base.jsonl base.jsonl
```

Then try the candidate with extra search charges. This intentionally blocks
the release (exit 1), and writes `review.html` for local inspection:

```bash
marginkit policy.json base.jsonl candidate.jsonl --html review.html
```

Open `review.html` in a browser. Expect one blocked account, with margin falling
from 97.90% to 47.90% and cost per successful task rising from $0.0021 to
$0.0521. The JSON printed to the terminal stores currency in billionths of a
USD and percentages in basis points. Exit 2 instead of 0 or 1 means invalid
input or a file error. Reports never overwrite existing files: to repeat the
demo, choose a new filename such as `--html review-2.html`.

For your own traces, keep the JSON output and HTML report private; both
contain account and task identifiers and financial details.

### Windows PowerShell quickstart

Use an empty directory and run each command in order. Calling the virtual
environment directly avoids PowerShell activation-policy changes.

```powershell
py -3 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install https://github.com/hasansazly/marginkit/releases/download/v0.5.1/marginkit_agent_ci-0.5.1-py3-none-any.whl
Invoke-WebRequest -Uri https://github.com/hasansazly/marginkit/archive/refs/tags/v0.5.1.zip -OutFile marginkit-v0.5.1.zip
& .\.venv\Scripts\python.exe -m zipfile -e marginkit-v0.5.1.zip .
Set-Location marginkit-0.5.1
& ..\.venv\Scripts\marginkit.exe policy.json base.jsonl base.jsonl
$LASTEXITCODE
& ..\.venv\Scripts\marginkit.exe policy.json base.jsonl candidate.jsonl --html review.html
$LASTEXITCODE
```

The two exit codes should be 0 and 1 respectively. If `py` is unavailable,
use `python` to create the environment after checking it is Python 3.10+.
To use the commands in later sections, either activate this virtual
environment in your preferred shell or call the executables under
`..\.venv\Scripts`.

For a saved evaluation export, try the [Promptfoo example](examples/PROMPTFOO.md).
See the [CLI timing protocol](docs/BENCHMARK_CLI_PROTOCOL.md) for the benchmark.

## Replay a prior release

```bash
marginkit-history runs.sqlite save production policy.json base.jsonl
marginkit-history runs.sqlite save proposed policy.json candidate.jsonl
marginkit-history runs.sqlite list
marginkit-history runs.sqlite compare production proposed --html changes.html
```

The last command deliberately exits 1 on these demo inputs. Open changes.html for the customer impact. Each run stores the full original trace and policy locally with SHA-256 checksums. Use unique names. Supply --policy policy.json during comparison to reprice both runs when the original policies differ. Checksums detect accidental corruption. The database is unencrypted and replay loads both traces into memory. Use trusted files with pseudonymous identifiers, remove sensitive fields first and keep the database out of source control.

## Try the demo
```sh
python3 marginkit.py policy.json base.jsonl candidate.jsonl
```
Five extra searches cut margin from 97.90% to 47.90%. The command exits 1 by design. Substitute base.jsonl for candidate.jsonl to see a pass.

## Use your own evaluation

Already use Promptfoo? [Replay two saved eval exports locally](examples/PROMPTFOO.md) without replacing your eval runner.

1. Export one JSON line per completed test case in each run. Match account and task strings exactly. Set ok from your evaluator. Include failed tasks.
2. List each charge as [event ID, meter name, integer units]. IDs are local to a task. Repeat the same ID for duplicate delivery and assign new IDs to billable retries. Separate cached tokens from uncached input. Use explicit zero usage for free work.
3. Set rates in integer billionths of a USD per unit and prices in the same currency units per success by account. Example prices are fictional. Use different meter names for different models. Include all delivery costs you want measured.
4. Set minimum margin, minimum success rate and maximum relative cost per success increase in basis points (100 = 1%). Use one fixed policy across runs. Zero revenue or zero successes fails. Growth is skipped when the baseline has no successes.
5. Run the command in CI after exporting both traces. Exit 0 passes, 1 blocks on policy and 2 indicates invalid input or file errors. JSON reports use integer currency units and round ratios down for display. Decisions use exact cross products. Keep customer identifiers pseudonymous in CI logs.

## Scope
This checks supplied traces. It cannot detect omitted charges or verify outcomes independently. It excludes fixed fees and tiers unless allocated upstream. It makes no live provider calls. MarginKit checks cost and quality before merge. Use application or provider controls to limit live requests, and billing records to reconcile actual spend. The included Actions workflow checks the engine using fixtures. Replace the demo steps with your own trace comparison to enforce a release policy.

## Reproduce
Run python3 -m unittest and python3 benchmark.py with assertions enabled. See RESULTS.txt for one local Python 3.12 run. Timing includes generation and comparison in memory and excludes JSON decoding. Each customer has 900 wins and 100 failures. A hidden tool loop affects only the last customer. The overall margin remains above 95%. The benchmark uses arithmetic series for expected costs. It measures synthetic accounting correctness and has no external competitor scores.

### Release-gate benchmarks

- [Synthetic release decisions](docs/RELEASE_GATE_VERIFICATION.md): per-account
  vs. pooled thresholds, with an independent oracle and clean controls.
- [Provider pricing parity](docs/BENCHMARK_PROVIDER_PARITY.md): 1,000 paired
  OpenAI/Anthropic fixtures compared against pinned LiteLLM.
- [Recorded OpenHands replay](docs/BENCHMARK_OPENHANDS.md): 499 task pairs and
  matching gate decisions against Promptfoo with the equivalent custom rule.

## Contributing
See [Contributing](CONTRIBUTING.md) for a minimal bug report and local tests.
For a suspected vulnerability or data exposure, see [Security](SECURITY.md)
instead of opening a public issue.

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
The v0.5.1 action writes aggregate dollar amounts to the GitHub job summary.
Do not run it with confidential data in a public workflow.

```yaml
- uses: hasansazly/marginkit@9f78885da540b5efc8cfd5f16aceab27fbc6cfb2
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

## Capture a real task in Python

Wrap an existing final text response from OpenAI Responses, Chat Completions or Anthropic Messages. This helper makes no network calls. Use a separate trace per task and a single writer per file.

```python
from margin_capture import Trace

def log_result(response, succeeded):
    trace = Trace("demo", "case-001")
    trace.record("openai", response)
    trace.tool("lookup-1", "search", 1)
    with open("run.jsonl", "a", encoding="utf8") as out:
        trace.write(out, ok=succeeded)
```

Record each retry before writing the task. Use "anthropic" for Messages. Only response ID, model, provider and selected numeric counters are extracted. Keep identifiers free of personal data. Missing counts cause an error. Supply separate events for tools and other fees. The caller must evaluate success and capture any billable failures without response objects.

## Test pricing without changing the release decision

```bash
python marginkit.py policy.json base.jsonl candidate.jsonl --scenarios scenarios.json --html contracts.html
```

The example delivers a task for $0.0521. A 60% margin requires $0.13025 per success. The $0.14 option meets that floor. The original gate still fails. Review the ten largest cost increases or lost successes ranked by added spend per customer. Task IDs are visible in JSON and HTML.

Each scenario maps every measured account to either a flat price per win or a contract object like the one in scenarios.json. The main policy prices field accepts both formats. Use exactly one complete billing period per customer per run. Each fee applies once, included successes consume the allowance, and remaining successes fill successive tiers. Units specify tier width and the last tier uses null for unlimited volume. No extrapolation is performed. Use a representative full period for subscription contracts. All money uses billionths of a USD.

Minimum revenue rounds up and requires positive revenue. The minimum flat price assumes one charge per success. A null result means there are no successes or the requested margin cannot cover positive spend. A pricing change cannot fix a quality failure.

## Reconcile actual costs

Run `marginkit-audit policy.json candidate.jsonl invoice.json`. Supply a normalized JSON object mapping each meter to its invoice total in billionths of USD before tax. Match the trace period, discounts and account scope. Differences equal billed minus estimated. Set --tolerance to the allowed absolute rounding difference per meter. Missing lines and untracked charges always fail, even if discrepancies cancel in the total. Exit codes are 0 for matched, 1 for differences, 2 for invalid input. The example is synthetic. Raw provider invoice formats and tax adjustments require preprocessing.
