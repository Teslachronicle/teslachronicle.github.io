#!/usr/bin/env python3
"""Validate events.json against events.schema.json, plus the cross-row rules a schema cannot express.

Run from the repo root: python3 tools/validate_ledger.py [path/to/events.json]
Needs: pip install jsonschema
"""
import json
import sys
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / "events.schema.json"


def label(data, path):
    """events[12] -> events[12 id=some-id] .field"""
    parts = list(path)
    text = ""
    ev_id = None
    for i, part in enumerate(parts):
        if isinstance(part, int):
            if i == 1 and parts[0] == "events":
                ev_id = data["events"][part].get("id") if isinstance(data["events"][part], dict) else None
                text += f"[{part}" + (f" id={ev_id}" if ev_id else "") + "]"
            else:
                text += f"[{part}]"
        else:
            text += ("." if text else "") + str(part)
    return text or "(root)"


def explain(error, where):
    if error.validator == "enum":
        return (
            f"{where}: {error.instance!r} is not allowed. Allowed: {', '.join(map(str, error.validator_value))}. "
            "Fix: use one of these values, or add the new value to events.schema.json "
            "(and check index.html renders it)."
        )
    if error.validator == "type" and None in (error.validator_value if isinstance(error.validator_value, list) else []):
        return f"{where}: {error.instance!r} must be a string or null. Fix: use null for 'no value', not a placeholder."
    if error.validator == "pattern" and where.endswith(".image"):
        return (
            f"{where}: {error.instance!r} is not a media path. "
            "Fix: use null when the event has no photo (not 'none'), or a path like media/name.jpg."
        )
    if error.validator == "pattern" and where.endswith(".date"):
        return f"{where}: {error.instance!r} does not match datePrecision. Fix: for year/quarter/month precision, date is the first day of the period."
    return f"{where}: {error.message}"


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "events.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8")))
    problems = [explain(e, label(data, e.absolute_path)) for e in sorted(validator.iter_errors(data), key=lambda e: list(map(str, e.absolute_path)))]

    events = [e for e in data.get("events", []) if isinstance(e, dict)]
    ids = Counter(e.get("id") for e in events)
    for ev_id, n in ids.items():
        if n > 1:
            problems.append(f"events: id {ev_id!r} appears {n} times. Fix: ids must be unique.")
    for e in events:
        for rid in e.get("relatedIds") or []:
            if rid not in ids:
                problems.append(f"events[id={e.get('id')}].relatedIds: {rid!r} is not an event id. Fix: correct the id or remove it.")

    for p in problems:
        print(f"{path.name}: {p}")
    if problems:
        print(f"\n{len(problems)} ledger problem(s).")
        return 1
    print(f"ok: {path.name} matches events.schema.json ({len(events)} events).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
