# Release results for automation

This guide describes the source checkout. Check the release notes before using
these options with a previously published wheel or action revision.

## Local or any CI runner

```sh
marginkit policy.json base.jsonl candidate.jsonl --summary-json decision.json >/dev/null
```

An evaluated comparison writes a new JSON file, including when a rule blocks
the candidate. It does not overwrite a file. Exit codes are unchanged: 0 passed,
1 blocked by policy, and 2 invalid input or a file error. Treat any other
nonzero code as an execution error. In automation use a fresh output directory
per run; never reuse a previous decision after a failed invocation.

Example counts-only result:

```json
{
  "schema_version": 1,
  "decision": "blocked",
  "accounts_checked": 1,
  "accounts_blocked": 1,
  "accounts_by_reason": {
    "cost_per_success_growth": 1,
    "margin": 0,
    "quality": 0
  }
}
```

Count each account once in the total. One account may fail multiple rules, so
the reason counts can add up to more than the total number blocked. Reject
unsupported schema versions and ignore unknown keys within a supported
version. No account, task or meter identifiers, prices, costs or raw input
text appear in this output. Counts can still be sensitive; only share with
the intended audience. Standard output still contains the detailed JSON by
default, so redirect or keep it private.

## GitHub Actions

Use a tested revision of the MarginKit action and give the step an ID
(for example, `id: budget`). `summary-mode: counts` omits financial
totals from the job summary; the default `totals` preserves earlier behavior.

Downstream steps can read `steps.budget.outputs.decision`,
`steps.budget.outputs.accounts-checked` and
`steps.budget.outputs.accounts-blocked`. The decision is `pass`, `blocked`
or `invalid`. Counts are unset for invalid input. A missing, unsupported or
inconsistent internal result is an execution error (exit 3) with no
decision fields; it is not a policy decision. To read a failing step's
outputs, use a later step that runs on failure. Don't set
`continue-on-error` on the production gate if it protects merges. Keep
baseline and policy files separate from changes under review; inspect detailed
parser errors locally, not in publicly visible logs.
