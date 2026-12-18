"""Compare preinstalled fresh-process CLI latency on one recorded release decision."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from benchmark_openhands import replay

ROOT = Path(__file__).resolve().parent
GOLDEN_BLOCKS = sorted(("astropy", "django", "matplotlib", "mwaskom", "pallets", "psf",
                        "pydata", "pylint-dev", "scikit-learn", "sphinx-doc", "sympy"))
ACCOUNTS = set(GOLDEN_BLOCKS) | {"pytest-dev"}


def run(command, cwd, env, want):
    start = perf_counter_ns()
    proc = subprocess.run(command, cwd=cwd, env=env, capture_output=True, timeout=60)
    elapsed_ms = (perf_counter_ns() - start) / 1e6
    if proc.returncode != want:
        raise RuntimeError(f"expected {want}, got {proc.returncode}: {proc.stderr.decode()[-2000:]}")
    return elapsed_ms, proc.stdout


def measure(baseline, candidate, promptfoo, trials):
    with TemporaryDirectory(prefix="marginkit-cli-") as temp:
        root = Path(temp)
        start = perf_counter_ns()
        info = replay(baseline, candidate, root / "replay")
        data = root / "replay"
        shared_prepare_ms = (perf_counter_ns() - start) / 1e6
        if info["marginkit"]["candidate"]["comparison"]["tasks"] != 499:
            raise ValueError("this protocol expects the pinned 499-pair OpenHands fixture")
        env = {**os.environ, "PROMPTFOO_CONFIG_DIR": str(root / "promptfoo-home"),
               "PROMPTFOO_DISABLE_TELEMETRY": "1", "PROMPTFOO_DISABLE_SHARING": "true",
               "PROMPTFOO_DISABLE_UPDATE": "1", "NO_COLOR": "1"}
        version = subprocess.check_output([promptfoo, "--version"], env=env, text=True).strip()
        if version != "0.126.0":
            raise ValueError(f"expected Promptfoo 0.126.0, got {version!r}")
        config = json.loads((data / "promptfoo.json").read_text())
        phase_configs = {}
        start = perf_counter_ns()
        for phase in ("control", "candidate"):
            dest = data / f"promptfoo-{phase}.json"
            dest.write_text(json.dumps({**config, "tests": [
                t for t in config["tests"] if t["vars"]["phase"] == phase
            ]}), encoding="utf-8")
            phase_configs[phase] = dest
        phase_setup_ms = (perf_counter_ns() - start) / 1e6
        result_path = data / "promptfoo-result.json"

        def sample(tool, phase):
            if tool == "marginkit":
                elapsed, raw = run([sys.executable, ROOT / "marginkit.py", "policy.json",
                                    "base.jsonl", f"{phase}.jsonl"], data, env,
                                   int(phase == "candidate"))
                verdicts = {a: bool(r["failures"]) for a, r in json.loads(raw).items()}
                report_bytes = len(raw)
            else:
                result_path.unlink(missing_ok=True)
                elapsed, _ = run([promptfoo, "eval", "--config", phase_configs[phase],
                                  "--no-cache", "--no-write", "--no-table",
                                  "--output", result_path], data, env,
                                 100 if phase == "candidate" else 0)
                raw = result_path.read_bytes()
                results = json.loads(raw)["results"]["results"]
                verdicts = {}
                for row in results:
                    args = row["testCase"]["vars"]
                    account = args["account"]
                    checks = row["gradingResult"]["componentResults"]
                    if (account in verdicts or args["phase"] != phase or len(checks) != 1
                            or checks[0]["reason"] not in ("growth within limit", "growth exceeds limit")
                            or checks[0]["pass"] is not row["success"]):
                        raise ValueError("unexpected Promptfoo assertion or duplicate result")
                    verdicts[account] = not row["success"]
                report_bytes = len(raw)
            expected = GOLDEN_BLOCKS if phase == "candidate" else []
            if set(verdicts) != ACCOUNTS or sorted(a for a, block in verdicts.items() if block) != expected:
                raise ValueError(f"{tool} has missing or unexpected {phase} decisions")
            return {"ms": round(elapsed, 3), "report_bytes": report_bytes}

        order = ["marginkit", "promptfoo"]
        controls = {tool: sample(tool, "control") for tool in order}
        warmups = [{tool: sample(tool, "candidate") for tool in order[::direction]}
                   for direction in (1, -1)]
        samples = [{tool: sample(tool, "candidate") for tool in order[::(-1 if i % 2 else 1)]}
                   for i in range(trials)]
        medians = {t: median(row[t]["ms"] for row in samples) for t in order}
        cpuinfo = Path("/proc/cpuinfo")
        cpu = next((line.split(":", 1)[1].strip() for line in cpuinfo.read_text().splitlines()
                    if line.startswith("model name")), None) if cpuinfo.exists() else None
        lock = promptfoo.parent.parent.parent / "package-lock.json"
        return dict(
            task_pairs=499, input_sha256=info["input_sha256"], python=platform.python_version(),
            node=subprocess.check_output(["node", "--version"], text=True).strip(),
            system=platform.platform(), cpu=cpu, promptfoo=version,
            npm_lock_sha256=hashlib.sha256(lock.read_bytes()).hexdigest() if lock.exists() else None,
            shared_prepare_ms=round(shared_prepare_ms, 3), phase_setup_ms=round(phase_setup_ms, 3),
            controls=controls, warmups=warmups, samples=samples, median_ms=medians,
            speed_ratio=round(medians["promptfoo"] / medians["marginkit"], 2),
            candidate_blocks=GOLDEN_BLOCKS, control_blocks=[],
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--promptfoo", type=Path, required=True)
    parser.add_argument("--trials", type=int, default=10)
    args = parser.parse_args()
    if args.trials < 6 or args.trials % 2:
        parser.error("use an even number of trials, at least six")
    result = measure(args.baseline.resolve(), args.candidate.resolve(),
                     args.promptfoo.absolute(), args.trials)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
