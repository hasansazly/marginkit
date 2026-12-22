# Add a cost gate to saved Promptfoo results

Keep using Promptfoo for the evaluation. This local example reads two saved
JSON eval exports and gives MarginKit the spend and quality outcome for each
matched case. It adds no dependency to MarginKit and makes no network calls.

## Try the synthetic example

```sh
python3 examples/enrichment_demo.py demo-output
python3 marginkit.py demo-output/policy.json demo-output/ledgers/base.jsonl \
  demo-output/control.jsonl
python3 marginkit.py demo-output/policy.json demo-output/ledgers/base.jsonl \
  demo-output/ledgers/candidate.jsonl --html demo-output/review.html
```

Use a new output directory. The baseline has ten fictional workspaces, eight
successes and $8 of recorded spend each. In the candidate, four responses
cost $1 more in one workspace and the outcomes don't change. Pooled cost per
success rises from $1 to $1.05, but that workspace rises from $1 to $1.50.
The 10% gate rejects only workspace-07 and the command exits 1 by design.
The separate control repeats an identical ledger event ID and still passes
with exit 0 because redelivery isn't a new charge.

## Use two existing exports

Give each test a pseudonymous workspace and case key in Promptfoo metadata:

```yaml
metadata:
  marginkit_account: workspace-07
  marginkit_case: case-03
```

Export one evaluated variant per run in [Promptfoo's JSON format](https://www.promptfoo.dev/docs/usage/command-line/#promptfoo-export-eval-evalid), with
matching keys, unchanged test variables and quality assertions for each case.
The bridge rejects changed saved test inputs or assertion definitions under
the same key before writing ledgers; prompt and provider changes are allowed.
This does not prove that external data, evaluator versions, or unrecorded
configuration are identical between runs. Use existing saved
exports; there is no need to run a provider for this tutorial.

```sh
python3 examples/promptfoo_export.py baseline.json candidate.json local-ledgers
```

Compare the resulting `base.jsonl` and `candidate.jsonl` with your own MarginKit
policy. Set `rates.provider_usd_nano` to 1. Set policy prices and thresholds
separately: the export does not contain your revenue. The demo price is
fictional and chosen so margin doesn't drive the result.

This deliberately narrow example expects Promptfoo 0.126-style
`results.results` rows, an explicit uncached response, a finite explicit USD
`response.cost` ($0–$1 million per case), and consistent ordinary grading
(`equals`, `contains`, `icontains`, `is-json`, `regex`, or `starts-with`).
Known costs of completed failed cases are included. Missing price is not zero;
an ungraded, cached, ambiguous or failed provider execution is not a successful
case. Unsupported exports should fail; don't fill in fields you can't verify.

This compares recorded response cost, not your invoices, credit debits,
provider retries, tool fees or grader spend unless those costs are explicitly
represented separately in your normal ledger. Original exports may contain
prompts, data and responses. Keep them private; the projection copies only
the two IDs, a boolean and an integer cost. Keep even those IDs pseudonymous.
