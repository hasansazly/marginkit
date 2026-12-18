# Verify the wheel outside the checkout

The clean-wheel workflow builds one wheel, checks its package metadata, and
verifies its SHA-256 before testing the same binary in fresh Linux virtual
environments on CPython 3.10 through 3.14. It does not upload to a package index
or change the release workflow.

To reproduce from a checkout with any tested interpreter on Linux:

```sh
python -m venv .build-venv
.build-venv/bin/python -m pip install build twine
.build-venv/bin/python -m build --outdir wheel-dist
.build-venv/bin/python -m twine check --strict wheel-dist/*
bash ci/smoke-wheel.sh wheel-dist/*.whl
```

Use an empty output directory to avoid testing an older wheel. Run the last
command with the target interpreter available as `python` on PATH. Installation
and smoke tests require no package index access. Only fixture data is copied to
the fresh working directory. The script verifies imports resolve to the
installed package, runs all three console commands, and checks the main
command's pass, policy rejection and invalid-input exit codes. It also checks
that HTML reports and snapshot replay work from the installed wheel.
