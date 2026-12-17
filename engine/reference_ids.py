"""Validate opaque references locally. No database access or row logging."""
import json
import re
from pathlib import Path

PREFIXES = {"party": "pty", "deal": "dl", "person": "per"}


def unique_pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("duplicate field")
        result[key] = value
    return result


def read(path):
    return json.loads(Path(path).read_text(), object_pairs_hook=unique_pairs)


def validate(index, rows, fields):
    if not fields or not set(fields) <= PREFIXES.keys():
        raise ValueError("unknown field")
    if type(index) is not dict or index.keys() != set(fields) or type(rows) is not list:
        raise ValueError("invalid envelope")
    known = {}
    for name in fields:
        values = index[name]
        if type(values) is not list or any(type(v) is not str or not re.fullmatch(
                PREFIXES[name] + r"_[0-9a-f]{32}", v) for v in values):
            raise ValueError("invalid identifier")
        known[name] = set(values)
        if len(known[name]) != len(values):
            raise ValueError("duplicate identifier")
    seen = set()
    for row in rows:
        if type(row) is not dict or row.keys() != set(fields):
            raise ValueError("unexpected fields")
        for key in fields:
            if type(row[key]) is not str or row[key] not in known[key]:
                raise ValueError("unknown reference")
        if row[fields[0]] in seen:
            raise ValueError("duplicate primary reference")
        seen.add(row[fields[0]])
    return len(seen)
