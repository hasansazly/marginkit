# MarginKit engineering handoff

The public beta is v0.5.0
(`c9b1795188cc538eb17e2de96cac92c502031926`). The separate 0.5.1rc1
candidate combines PRs #1, #3, #4, #5, and #6. PR #2 remains independent:
its measured memory savings came with a runtime cost.

Use the integration PR's pinned commit and Actions links as the source of
truth for the tested candidate. Do not infer the success of a combined
candidate from the individual PR checks.

## Evidence already collected

- The pooled benchmark and exact account and reason diagnostics are in PR #4.
- Linux clean wheel installation on 3.10 through 3.14 is automated in PR #5.
- PR #3 records pricing parity against pinned LiteLLM.
- PR #6 replays 499 matched recorded tasks; MarginKit and Promptfoo agreed on
  all 24 group decisions. This is not a competitor win or production validation.

## Next action

Check the integration PR's build, install matrix, and release-gate runs for
its exact head. If green, present that commit and the decision to the owner;
do not merge, tag, publish, or post an announcement without their approval.
Use the candidate instructions to reproduce the install and smoke checks.
