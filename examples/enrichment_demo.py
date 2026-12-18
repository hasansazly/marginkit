"""Write synthetic Promptfoo-shaped inputs for the local enrichment tutorial."""
import argparse
import json
from pathlib import Path

from promptfoo_export import NANO, convert


def export(regression):
    rows = []
    for workspace in range(1, 11):
        for case in range(1, 11):
            ok = case <= 8
            cost = 0.8 + (1 if regression and workspace == 7 and case <= 4 else 0)
            rows.append({
                "success": ok,
                "failureReason": 0 if ok else 1,
                "gradingResult": {"pass": ok, "componentResults": [
                    {"pass": ok, "assertion": {"type": "equals"}}
                ]},
                "response": {"cached": False, "cost": cost},
                "testCase": {"metadata": {"marginkit_account": f"workspace-{workspace:02}",
                                          "marginkit_case": f"case-{case:02}"}},
            })
    return {"results": {"results": rows}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    out = args.directory
    out.mkdir(mode=0o700, exist_ok=False)
    for name, regressed in (("before", False), ("after", True)):
        (out / f"{name}.json").write_text(json.dumps(export(regressed)), encoding="utf-8")
    convert(out / "before.json", out / "after.json", out / "ledgers")

    policy = dict(rates={"provider_usd_nano": 1}, prices={f"workspace-{i:02}": 100*NANO
                  for i in range(1, 11)}, margin_bp=0, quality_bp=0, growth_bp=1000)
    (out / "policy.json").write_text(json.dumps(policy), encoding="utf-8")

    # Once normalized, replay the same event ID. It is redelivery, not new spend.
    clean = (out / "ledgers/base.jsonl").read_text(encoding="utf-8").splitlines()
    first = json.loads(clean[0])
    first["events"].append(first["events"][0])
    clean[0] = json.dumps(first)
    (out / "control.jsonl").write_text("\n".join(clean) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
