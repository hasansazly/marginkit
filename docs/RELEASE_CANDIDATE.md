# Verify the MarginKit 0.5.1 candidate

This candidate is not a published package. The [0.5.0 GitHub beta](https://github.com/hasansazly/marginkit/releases/tag/v0.5.0)
remains the public release.

## Clean start

Check out the candidate commit, then run from its root on Linux with Python
3.10–3.14 on PATH. Build tools are installed only in the temporary build
environment; the MarginKit wheel has no runtime dependencies.

```sh
builddir="$(mktemp -d)"
python -m venv "$builddir/build"
"$builddir/build/bin/python" -m pip install build twine
"$builddir/build/bin/python" -m build --outdir "$builddir/dist"
"$builddir/build/bin/python" -m twine check --strict "$builddir"/dist/*
bash ci/smoke-wheel.sh "$builddir"/dist/*.whl
```

The smoke script installs into a separate fresh environment and verifies the
installed commands from a directory containing only fixture data. It checks
that an unchanged workload passes, a costly workload blocks with exit 1 and
writes a report, and a bad input is rejected with exit 2. It also exercises
invoice reconciliation and snapshot replay.

## Review the evidence

Run `python -m unittest test_account_oracle` for the fixed-seed independent
ledger checks. On GitHub, the clean wheel workflow uploads the wheel, source
distribution and SHA-256 manifest together as `reviewed-distributions`.
Use that exact artifact after all five install jobs pass. See the
[release checklist](RELEASE_CHECKLIST.md) before any publication.

- The synthetic release decisions demonstrate the difference between a pooled
  threshold and a per-account threshold. They do not demonstrate a named
  competitor win.
- The recorded OpenHands comparison uses different historical harnesses.
  It shows a cost-versus-success trade-off, not a controlled model comparison.
- The Promptfoo comparison was run locally against the pinned direct package.
  It is not part of the regular install workflow.
- The merge does not publish a package. Publishing should be a separate
  approval with the exact tested version, commit and asset hashes. The old
  0.5.0 publishing path is not a new candidate release pipeline.
