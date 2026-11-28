"""Failures a row has on its own (everything except links)."""
import math
import re
from collections import Counter
from datetime import datetime


def row_failures(table, df):
    out = [[] for _ in range(len(df))]

    key_rules = dict(table.columns.get(table.key, {}))
    key_rules["required"] = True  # a key can never be empty
    key_rules.pop("unique", None)  # duplicates get their own reason below
    _add(out, _column_failures(table.key, df[table.key].tolist(), key_rules))
    for i in _repeated(df[table.key].tolist()):
        out[i].append("duplicate key")

    for column, rules in table.columns.items():
        if column != table.key:
            _add(out, _column_failures(column, df[column].tolist(), rules))
    return out


def _add(out, more):
    for reasons, extra in zip(out, more):
        reasons.extend(extra)


def _parse(value, kind):
    """Parse a stripped, non-empty value. Raises ValueError if it is not that type."""
    if kind == "int":
        return int(value)
    if kind == "float":
        number = float(value)
        if not math.isfinite(number):
            raise ValueError(value)
        return number
    if kind == "date":
        return datetime.strptime(value, "%Y-%m-%d").date()
    return value


def _column_failures(column, values, rules):
    kind = rules.get("type", "str")
    out = [[] for _ in values]
    for i, value in enumerate(values):
        v = value.strip()
        if not v:
            if rules.get("required"):
                out[i].append(f"{column} missing")
            continue
        try:
            parsed = _parse(v, kind)
        except ValueError:
            out[i].append(f"{column} not {kind}")
            continue
        if "min" in rules and parsed < rules["min"]:
            out[i].append(f"{column} below min {rules['min']}")
        if "max" in rules and parsed > rules["max"]:
            out[i].append(f"{column} above max {rules['max']}")
        if "allowed" in rules and v not in {str(a) for a in rules["allowed"]}:
            out[i].append(f"{column} not allowed")
        if "regex" in rules and not re.fullmatch(rules["regex"], v):
            out[i].append(f"{column} bad format")
    if rules.get("unique"):
        for i in _repeated(values):
            out[i].append(f"{column} not unique")
    return out


def _repeated(values):
    """Indexes of non-empty values that appear more than once."""
    cleaned = [v.strip() for v in values]
    counts = Counter(v for v in cleaned if v)
    return [i for i, v in enumerate(cleaned) if v and counts[v] > 1]
