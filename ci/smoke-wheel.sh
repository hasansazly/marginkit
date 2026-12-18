#!/usr/bin/env bash
# Install the exact supplied wheel and exercise it from a directory with no source code.
set -euo pipefail

if [[ $# != 1 ]]; then
  echo "usage: bash ci/smoke-wheel.sh PATH_TO_WHEEL" >&2
  exit 2
fi
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
wheel=$(realpath -- "$1")
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
unset PYTHONPATH PYTHONHOME
export LC_ALL=C PIP_DISABLE_PIP_VERSION_CHECK=1

cp -- "$repo"/{policy.json,base.jsonl,candidate.jsonl,invoice.json,scenarios.json} "$work/"
cd -- "$work"
python -m venv venv
vp="$work/venv/bin"
"$vp/python" --version
sha256sum -- "$wheel"
"$vp/python" -I -m pip install --no-index --no-deps "$wheel"
"$vp/python" -I -m pip check
"$vp/python" -I - <<'PY'
from importlib import import_module
from pathlib import Path
from sysconfig import get_path

purelib = Path(get_path("purelib")).resolve()
for name in ("marginkit", "margin_audit", "margin_capture", "margin_contracts", "margin_history"):
    location = Path(import_module(name).__file__).resolve()
    if not location.is_relative_to(purelib):
        raise SystemExit(f"{name} was not loaded from the installed wheel: {location}")
PY

expect_exit() {
  local expected=$1 status=0
  shift
  "$@" > smoke.stdout 2> smoke.stderr || status=$?
  if [[ "$status" != "$expected" ]]; then
    cat smoke.stdout smoke.stderr >&2
    printf 'Expected exit %s, got %s from %s\n' "$expected" "$status" "$*" >&2
    return 1
  fi
}

expect_exit 0 "$vp/marginkit" policy.json base.jsonl base.jsonl --scenarios scenarios.json
expect_exit 1 "$vp/marginkit" policy.json base.jsonl candidate.jsonl --html review.html
test -s review.html
printf 'not JSON\n' > invalid.jsonl
expect_exit 2 "$vp/marginkit" policy.json base.jsonl invalid.jsonl
expect_exit 0 "$vp/marginkit-audit" policy.json candidate.jsonl invoice.json
expect_exit 0 "$vp/marginkit-history" runs.sqlite save before policy.json base.jsonl
expect_exit 0 "$vp/marginkit-history" runs.sqlite save after policy.json candidate.jsonl
expect_exit 0 "$vp/marginkit-history" runs.sqlite list
grep -F before smoke.stdout
grep -F after smoke.stdout
expect_exit 1 "$vp/marginkit-history" runs.sqlite compare before after --html replay.html
test -s replay.html
echo 'Clean wheel smoke test passed.'
