# Release gate verification — 2026-12-18

PR #4 head `311060984c038b0062dffcfe0d98561f7b335432`, tested merge ref `0b746409fa90258bba6b2f0fad281f30cf79282e` against main `c9b1795188cc538eb17e2de96cac92c502031926`.

Verified GitHub Actions job 154931781228 in https://github.com/hasansazly/marginkit/actions/runs/50234396000 completed successfully on CPython 3.12.16, Ubuntu 26.04. Command `python benchmark_release_gate.py > release-gate-results.json` exited zero, which enforces zero MarginKit false positives and false negatives. Raw output uploaded: https://github.com/hasansazly/marginkit/actions/runs/50234396000/artifacts/17199207522 (ZIP SHA256 `637f5e3f1a930b8200a5eb0a5e3a875a83f1a217317fc8915a7d8142f7e14dc5`). Existing MarginKit CI also passed: https://github.com/hasansazly/marginkit/actions/runs/50234396042.

Analytical cross-check of protocol (not extracted artifact): 31 positive and 12 negative scenarios; MarginKit TP31/TN12/FP0/FN0 follows from the zero-error assertion. Pooled gate should have TP11/TN12/FP0/FN20: global and localized margin cases block, localized growth equals pooled 10% boundary and localized quality is diluted. Verify raw artifact before quoting pooled counts as measured. Synthetic policy-specific comparison only, not a named competitor win. Ground truth deliberately uses per-account policy.

Next: sanitized pilot with provenance and no private identifiers, then clean wheel installation matrix. PRs #1–4 remain unmerged; no publication authorized. CI warns Node 20 action versions are deprecated; consider a separate compatibility update after verifying supported action versions.
