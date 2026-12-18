# MarginKit engineering contract

Status: engineering plan; NOT a claim of completed implementation or benchmark superiority.

## Mission
Make MarginKit a trusted, local-first, open-source CI release gate for the unit economics of AI-agent changes. Compare matched baseline/candidate workloads by customer; catch cost, quality and margin regressions before release. Preserve the simple offline deterministic core and explicit limitations.

## Core principles (Karpathy-inspired, not attributed to an unverified official skill)
1. Read the repository and reproduce before modifying. Never guess API behavior.
2. Make the smallest understandable change that resolves a verified user problem.
3. State a falsifiable hypothesis and test it. Prefer simple code over unnecessary abstractions.
4. Keep validation independent from implementation. Separate fixtures from ground-truth oracles.
5. Never claim benchmark victory without identical workloads, published competitor versions, hardware, and reproducible commands.
6. Treat all external/untrusted input as adversarial. Fail closed, report actionable errors, never execute provided input.
7. Do not bypass CI, alter tests to conceal failures, silently loosen acceptance gates, or fabricate evidence.
8. Maintain documentation and a persistent handoff log after each bounded task.

## Work plan and acceptance gates
### P0: Baseline and quality
- Inventory architecture, entrypoints, public APIs, package, workflows, release provenance, and dependency licenses.
- Reproduce `python -m unittest discover -v`, `python benchmark.py`, install wheel/sdist and CLI smoke tests on Python 3.10 through a current stable version.
- Audit malformed traces, duplicate event IDs, accidental PII in reports, unbounded input, filesystem errors, integer overflow assumptions, missing meter rates, price contract corner cases, and exit codes.
- Record actual commands, environment, git SHA and outcomes. Fix failures with regression tests.

### P1: Compatibility and correctness
- Define a versioned JSONL schema and schema evolution policy.
- Test OpenAI/Anthropic text responses, caching, retries, failures, mixed providers, tools, subscription/tier pricing, billing reconciliation and trace replay.
- Build independent reference oracle: slow but obviously correct ledger, exact integer arithmetic.
- Add deterministic randomized/property-style tests, mutation tests where practical, fuzz invalid inputs, and isolated security tests.
- Preserve backward compatibility unless explicitly versioned and documented.

### P2: User-facing capabilities
- Publish complete minimal quickstart, one self-contained GitHub Actions integration, sample failure report, migration guides, and troubleshooting.
- Add stable machine-readable summary suitable for PR comments; never leak customer identifiers by default.
- Evaluate integrations with LiteLLM and Langfuse via import/export adapters, without requiring their hosted services in the core.
- Add basic diagnostics, fail-closed configuration validation, and small CLI ergonomics improvements.

### P3: Competitive benchmark
- Compare MarginKit against credible alternatives (LiteLLM for text cost-accounting parity; Langfuse for observed/evaluated cost use cases) ONLY on overlapping, comparable functionality.
- Define benchmark suites before tuning: arithmetic correctness, duplicate redelivery, mismatch detection, synthetic 10k/100k/1m events, resident memory, runtime, cold start, installation and integration ergonomics.
- Use pinned versions, hardware/OS, 5+ independent repeated trials, warmup policy, peak RSS, median/p95, workload SHA256, public fixtures, exact commands and confidence intervals where meaningful.
- Set defensible goals: 100% correctness on declared valid fixtures, 100% block on invalid fixtures, zero known false passes in adversarial test suite, reproducible CI pass and one clearly named metric where MarginKit demonstrably leads.
- If competitors have no comparable capability, report 'not comparable'; if MarginKit loses, document the result rather than changing the test to force a win.
- Keep synthetic and real-world data claims explicitly separate.

### P4: Open-source launch
- Review Apache-2.0 attribution, NOTICE where needed, third-party licenses, CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, issue/PR templates, release checklist, CHANGELOG, reproducible installs, signed/provenance artifacts where supported.
- Enforce lint/type/test/build/security gates and least-privilege workflow permissions.
- Manual approval required for package publication, new external services/spending, secrets/permissions changes, irreversible changes, or public marketing claims.
- Prepare docs, benchmark report, demo GIF/video storyboard, X/Product Hunt/Hacker News/GitHub launch copy without invented usage or performance numbers.

## Definition of done
A new user can install from a pinned release, evaluate a baseline against a candidate, understand precisely why a customer release is blocked, and use a documented CI gate. All release-blocking CI checks pass on tagged SHA, built artifacts match source, independent oracle and adversarial fixtures pass, security/privacy review issues are resolved, benchmark results are reproducible, known limitations are explicit, and publication is approved by owner.

## Execution protocol
For each issue: INSPECT -> SPECIFY -> IMPLEMENT -> TEST -> BENCHMARK IF RELEVANT -> REVIEW -> DOCUMENT -> PR. Capture objective evidence and test output. If blocked, create a precise blocker issue; do not silently skip it. Work on feature branches and leave merge/release decisions to review. Do not assume that ChatGPT session resets automatically trigger new execution.

## Cross-session handoff
Use `docs/AGENT_HANDOFF.md` as the continuously updated execution log with:
- main and working branch SHAs
- current phase + issue/PR links
- exact commands, exit codes, actual CI links and benchmark hashes
- what changed, unresolved questions and next three scoped steps
- cost/security/publication approvals needed
- explicit distinction between completed, tested, planned and blocked

An agent can resume only when separately invoked by the user or by a configured, authenticated cloud runner. GitHub Actions may run deterministic workflows without an open laptop; scheduled CI is not a free or unlimited autonomous development agent.
