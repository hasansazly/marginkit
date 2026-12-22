"""Offline agent financial regression checks."""
import argparse
from heapq import nlargest
from margin_contracts import settle, target, validate, simulate
import json
import os
from collections import Counter, defaultdict
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(items):
    result = dict(items)
    require(len(result) == len(items), "duplicate JSON key")
    return result


def decode(text):
    return json.loads(text, object_pairs_hook=unique)


def number(x):
    require(type(x) is int and x >= 0, "expected nonnegative integer")
    return x


def label(x):
    require(isinstance(x, str) and x.strip(), "missing identifier")
    try:
        x.encode("utf8")
    except UnicodeEncodeError:
        raise ValueError("identifier must be valid Unicode") from None
    return x


def charges(call):
    """Expand one final, text-only response into distinct billable meters."""
    uid = label(call["id"])
    model = label(call["model"])
    provider = call["provider"]
    usage = call["usage"]
    incoming = number(usage["input_tokens"])
    counts = {"output": number(usage["output_tokens"])}
    if provider == "openai":
        cached = number(usage["input_tokens_details"]["cached_tokens"])
        counts.update(input=number(incoming - cached), cached=cached)
    elif provider == "anthropic":
        counts.update(input=incoming, cached=number(usage["cache_read_input_tokens"]))
        writes = number(usage["cache_creation_input_tokens"])
        if writes or usage.get("cache_creation"):
            split = usage["cache_creation"]
            short = number(split["ephemeral_5m_input_tokens"])
            long = number(split["ephemeral_1h_input_tokens"])
            require(short + long == writes, "cache write totals disagree")
            counts.update(write5m=short, write1h=long)
    else:
        raise ValueError("unknown provider")
    return uid, {f"{provider}/{model}/{k}": v for k, v in counts.items()}


def expand(row):
    require(isinstance(row, dict), "expected task object")
    if "calls" not in row:
        return row
    row = row.copy()
    calls = row.pop("calls")
    require(isinstance(calls, list) and calls, "missing calls")
    extra = row.get("events", [])
    require(isinstance(extra, list), "invalid events")
    events = list(extra)
    seen = {}
    for call in calls:
        uid, meters = charges(call)
        if uid in seen:
            require(seen[uid] == meters, "conflicting response ID")
            continue
        seen[uid] = meters
        for meter, units in meters.items():
            if units:
                events.append([json.dumps([uid, meter]), meter, units])
    # Preserve explicit evidence of zero usage for an otherwise empty task.
    # Nonzero usage and explicit tool events retain their existing behavior.
    # As with raw zero-unit events, each emitted meter still needs a rate.
    if not events:
        for uid, meters in seen.items():
            for meter, units in meters.items():
                events.append([json.dumps([uid, meter]), meter, units])
    row["events"] = events
    return row


def aggregate(rows, policy):
    rates = policy["rates"]
    prices = policy["prices"]
    tasks = {}
    accounts = defaultdict(Counter)
    costs = defaultdict(Counter)
    for row in map(expand, rows):
        require(set(row) == {"account", "task", "ok", "events"}, "invalid task fields")
        account = label(row["account"])
        key = account, label(row["task"])
        require(key not in tasks, "duplicate task")
        task_cost = 0
        ok = row["ok"]
        require(type(ok) is bool, "expected boolean outcome")
        events = row["events"]
        require(isinstance(events, list) and events, "missing events")
        seen = {}
        for event in events:
            require(isinstance(event, list) and len(event) == 3, "invalid charge")
            uid, meter, units = event
            label(uid)
            label(meter)
            number(units)
            if uid in seen:
                require(seen[uid] == event, "conflicting duplicate charge")
                continue
            seen[uid] = event
            amount = units * number(rates[meter])
            costs[account][meter] += amount
            task_cost += amount
        tasks[key] = (task_cost, ok)
        stats = accounts[account]
        stats["tasks"] += 1
        stats["wins"] += ok

    require(tasks, "empty workload")
    for account, stats in accounts.items():
        stats["revenue"] = settle(prices[account], stats["wins"])
        stats["cost"] = sum(costs[account].values())
    return tasks, accounts, costs


def compare(base, candidate, policy):
    require(set(policy) == {"rates", "prices", "margin_bp", "quality_bp", "growth_bp"},
            "invalid policy fields")
    margin, quality, growth = [number(policy[k]) for k in
                               ("margin_bp", "quality_bp", "growth_bp")]
    require(max(margin, quality) <= 10000, "invalid basis points")
    for field in ("rates", "prices"):
        require(isinstance(policy[field], dict), "expected policy mapping")
        for name, value in policy[field].items():
            label(name)
            (validate if field == "prices" else number)(value)
    keys, old, before = aggregate(base, policy)
    other, new, after = aggregate(candidate, policy)
    require(keys.keys() == other.keys(), "unmatched workload")
    changes = defaultdict(list)
    for (account, task), (cost, ok) in other.items():
        previous, was_ok = keys[account, task]
        if cost > previous or (was_ok and not ok):
            changes[account].append((cost - previous, task, was_ok, ok))
    report = {}
    for account, b in new.items():
        a = old[account]
        reasons = []
        if not b["wins"] or b["wins"] * 10000 < quality * b["tasks"]:
            reasons.append("quality")
        if not b["revenue"] or b["cost"] * 10000 > (10000 - margin) * b["revenue"]:
            reasons.append("margin")
        if a["wins"] and b["cost"] * a["wins"] * 10000 > a["cost"] * b["wins"] * (10000 + growth):
            reasons.append("cost per success growth")
        for s in (a, b):
            s["profit"] = s["revenue"] - s["cost"]
            s["margin_bp"] = s["profit"] * 10000 // s["revenue"] if s["revenue"] else None
            s["cost_per_success"] = s["cost"] // s["wins"] if s["wins"] else None
        delta = after[account].copy()
        delta.subtract(before[account])
        minimum, price = target(b["cost"], b["wins"], margin)
        shortfall = None if minimum is None else max(0, minimum - b["revenue"])
        drivers = [dict(task=t, cost_change=d, previously_ok=x, ok=y)
                   for d, t, x, y in nlargest(10, changes[account])]
        report[account] = dict(base=a, candidate=b, delta_by_meter=delta, failures=reasons,
                               minimum_revenue=minimum, revenue_gap=shortfall,
                               minimum_flat_price=price, task_drivers=drivers)
    return report


def summary(report):
    blocked = sum(bool(row["failures"]) for row in report.values())
    lines = [f"## MarginKit · {blocked} of {len(report)} accounts blocked",
             "", "| Metric | Baseline | Candidate |", "|---|---:|---:|"]
    for key in ("tasks", "wins", "cost", "revenue", "profit"):
        values = [sum(r[side][key] for r in report.values()) for side in ("base", "candidate")]
        if key not in ("tasks", "wins"):
            values = [usd(v) for v in values]
        lines.append(f"| {key} | {values[0]} | {values[1]} |")
    for reason in ("quality", "margin", "cost per success growth"):
        lines.append(f"\n- {reason}: {sum(reason in r['failures'] for r in report.values())}")
    return "\n".join(lines) + "\n"


def usd(n):
    dollars, fraction = divmod(abs(n), 10**9)
    return f"{'-' if n < 0 else ''}${dollars:,}.{fraction:09d}".rstrip("0").rstrip(".")


def write_report(dest, content):
    """Create a local report without granting other users read access or overwriting."""
    # Validate the encoding before opening the new file, so malformed Unicode
    # cannot leave an empty artifact. The caller's umask can restrict further.
    data = content.encode("utf8")
    with open(dest, "xb", opener=lambda path, flags: os.open(path, flags, 0o600)) as output:
        output.write(data)


def dashboard(report):
    from html import escape
    blocked = sum(bool(r["failures"]) for r in report.values())
    cards = []
    for name, r in sorted(report.items(), key=lambda item: item[1]["candidate"]["profit"]):
        reasons = ", ".join(r["failures"])
        rows = []
        for key in ("tasks", "wins", "cost", "cost_per_success", "revenue", "profit", "margin_bp"):
            def fmt(v):
                if v is None:
                    return "—"
                if key == "margin_bp":
                    whole, fraction = divmod(abs(v), 100)
                    return f"{'-' if v < 0 else ''}{whole}.{fraction:02d}%"
                return str(v) if key in ("tasks", "wins") else usd(v)
            a, b = (fmt(r[k][key]) for k in ("base", "candidate"))
            rows.append(f"<tr><td>{key.replace('_bp','').replace('_',' ')}</td><td>{a}</td><td>{b}</td></tr>")
        meters = "".join(f"<li>{escape(k)} · {usd(n)}</li>" for k, n in
                         sorted(r["delta_by_meter"].items(), key=lambda x: -abs(x[1])) if n)
        gap = r["revenue_gap"]
        need = usd(gap) if gap is not None else "Unreachable at current cost"
        price = r["minimum_flat_price"]
        equivalent = usd(price) if price is not None else "Unavailable"
        drivers = "".join(f"<li>{escape(x['task'])} · {usd(x['cost_change'])} · "
                          f"{'success' if x['ok'] else 'failed'}</li>" for x in r["task_drivers"])
        options = "".join(f"<li>{escape(k)} · profit {usd(v['profit'])} · "
                          f"{'meets margin' if v['meets_margin'] else 'below margin'}</li>"
                          for k, v in r.get("scenarios", {}).items())
        if options:
            options = f"<h3>Alternative contracts</h3><ul>{options}</ul>"
        cards.append(f"""<details class="{'bad' if reasons else 'good'}" {'open' if reasons else ''}>
        <summary><b>{escape(name)}</b> · {reasons or 'Passed'}</summary>
        <table><tr><th>Metric</th><th>Baseline</th><th>Candidate</th></tr>{''.join(rows)}</table>
        <h3>Margin target</h3>Revenue gap {need} · Minimum flat price per success {equivalent}
        {options}<h3>Task changes by added cost</h3><ul>{drivers or '<li>None</li>'}</ul>
        <h3>Change in spend</h3><ul>{meters or '<li>Unchanged</li>'}</ul></details>""")
    return """<!doctype html><html lang=en><meta charset=utf-8>
    <meta name=viewport content="width=device-width,initial-scale=1"><title>MarginKit review</title>
    <style>body{background:#101821;color:#eef5ff;font:16px/1.6 system-ui;max-width:860px;margin:auto;padding:5vw}
    header,h3{color:#77e2cf;letter-spacing:.12em;text-transform:uppercase;font-size:13px}
    details,input{background:#1c2836;padding:1rem;border:1px solid #374963;border-radius:12px;margin:12px 0;overflow:auto;color:inherit}
    summary{cursor:pointer;color:#77e2cf}.bad summary{color:#ffb58e}b{color:white}
    table{width:100%;text-align:right;margin-top:1rem;font-variant-numeric:tabular-nums}
    td,th{border-bottom:1px solid #374963;padding:.4rem}tr>:first-child{text-align:left}
    </style><header>MarginKit / Release review</header>""" + f"""
    <h1>{blocked} of {len(report)} accounts blocked</h1>
    <input id=q type=search placeholder="Filter accounts" aria-label="Filter accounts">
    <label><input id=f type=checkbox> Blocked only</label>""" + "".join(cards) + """
    <script>const query=document.querySelector('#q'), failures=document.querySelector('#f');
    document.oninput=()=>document.querySelectorAll('details').forEach(d=>{
    d.hidden=(failures.checked && d.classList.contains('good')) ||
    !d.querySelector('b').textContent.toLowerCase().includes(query.value.toLowerCase())})
    </script></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("policy", "base", "candidate"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--html", type=Path)
    parser.add_argument("--summary", type=Path)
    parser.add_argument("--scenarios", type=Path, help="Named alternative contracts JSON")
    args = parser.parse_args()
    try:
        policy = decode(args.policy.read_text(encoding="utf8"))
        with args.base.open(encoding="utf8") as a, args.candidate.open(encoding="utf8") as b:
            result = compare(map(decode, a), map(decode, b), policy)
        if args.scenarios:
            simulate(result, decode(args.scenarios.read_text(encoding="utf8")))
        for dest, render in ((args.html, dashboard), (args.summary, summary)):
            if dest:
                write_report(dest, render(result))
        print(json.dumps(result, indent=2, sort_keys=True))
        return int(any(r["failures"] for r in result.values()))
    except (ValueError, TypeError, KeyError, OSError, IndexError, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
