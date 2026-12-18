"""Save local workload snapshots and replay two runs under the same policy."""
import argparse
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from marginkit import compare, decode, dashboard, label, require


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unpack(blob):
    return map(decode, blob.decode("utf8").splitlines())


def save(db, name, policy, trace):
    label(name)
    compare(unpack(trace), unpack(trace), decode(policy.decode("utf8")))
    db.execute("""CREATE TABLE IF NOT EXISTS runs (
        name TEXT PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP,
        policy BLOB NOT NULL, trace BLOB NOT NULL,
        policy_hash TEXT NOT NULL, trace_hash TEXT NOT NULL)""")
    with db:
        db.execute("INSERT INTO runs(name,policy,trace,policy_hash,trace_hash) VALUES(?,?,?,?,?)",
                   (name, policy, trace, digest(policy), digest(trace)))


def read(db, name):
    row = db.execute("SELECT policy, trace, policy_hash, trace_hash FROM runs WHERE name=?",
                     (name,)).fetchone()
    require(row is not None, "unknown run")
    policy, trace, p, t = row
    require(digest(policy) == p and digest(trace) == t, "snapshot checksum mismatch")
    return policy, trace


def replay(db, base, candidate, override=None):
    a, before = read(db, base)
    b, after = read(db, candidate)
    policy = decode(a.decode("utf8"))
    if override is not None:
        policy = override
    else:
        other = decode(b.decode("utf8"))
        require(json.dumps(policy, sort_keys=True) == json.dumps(other, sort_keys=True),
                "policies differ, select one explicitly with --policy")
    return compare(unpack(before), unpack(after), policy)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    commands = parser.add_subparsers(dest="mode", required=True)
    add = commands.add_parser("save")
    add.add_argument("name")
    add.add_argument("policy", type=Path)
    add.add_argument("trace", type=Path)
    commands.add_parser("list")
    diff = commands.add_parser("compare")
    diff.add_argument("base")
    diff.add_argument("candidate")
    diff.add_argument("--policy", type=Path)
    diff.add_argument("--html", type=Path)
    args = parser.parse_args()
    try:
        if args.mode == "save":
            if not args.database.exists():
                args.database.touch(mode=0o600, exist_ok=False)
        else:
            require(args.database.is_file(), "missing history database")
        with closing(sqlite3.connect(args.database)) as db:
            if args.mode == "save":
                save(db, args.name, args.policy.read_bytes(), args.trace.read_bytes())
                return 0
            if args.mode == "list":
                db.row_factory = sqlite3.Row
                rows = db.execute("SELECT name,created,policy_hash,trace_hash FROM runs ORDER BY rowid")
                print(json.dumps([dict(r) for r in rows], indent=2))
                return 0
            policy = decode(args.policy.read_text(encoding="utf8")) if args.policy else None
            require(policy is not None or not args.policy, "invalid policy")
            result = replay(db, args.base, args.candidate, policy)
            if args.html:
                with args.html.open("x", encoding="utf8") as output:
                    output.write(dashboard(result))
            print(json.dumps(result, sort_keys=True, indent=2))
            return int(any(r["failures"] for r in result.values()))
    except (sqlite3.Error, ValueError, OSError, KeyError, TypeError, IndexError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
