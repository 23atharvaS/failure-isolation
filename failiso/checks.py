"""
checks.py

Project: Failure Isolation in Linked Datasets
Course: AAI/CPE/EE 551
Authors: Atharva Sawant, Kevin Mudaliar, Drishti Parekh
Date: December 2026

Checks the failures a row has on its own, without looking at links: missing
required values, wrong types (int, float, date), values outside min/max, values
not in the allowed list, values that do not match a regex, repeated values in
a unique column and duplicate keys. Each row gets a list of reason strings; an
empty list means the row passed.
"""
import math
import re
from collections import Counter
from datetime import datetime


def row_failures(table, df):
    """Return one list of failure reasons per row of df.

    table: the LinkedTable whose key and column rules apply.
    df: the table's rows, every cell as text.
    """
    out = [[] for _ in range(len(df))]

    key_rules = dict(table.columns.get(table.key, {}))
    key_rules["required"] = True  # a key can never be empty
    key_rules.pop("unique", None)  # duplicates get their own reason below
    _add(out, _column_failures(table.key, df[table.key].tolist(), key_rules))
    for i in _repeated(df[table.key].tolist()):
        out[i].append("duplicate key")

    for column, rules in table.columns.items():
        # the key column was already checked above with its forced rules
        if column != table.key:
            _add(out, _column_failures(column, df[column].tolist(), rules))
    return out


def _add(out, more):
    """Append each row's extra reasons from more onto the same row in out."""
    for reasons, extra in zip(out, more):
        reasons.extend(extra)


def _parse(value, kind):
    """Parse a stripped, non-empty value. Raises ValueError if it is not that type."""
    if kind == "int":
        return int(value)
    if kind == "float":
        number = float(value)
        # float() accepts "nan" and "inf", which are never real amounts
        if not math.isfinite(number):
            raise ValueError(value)
        return number
    if kind == "date":
        return datetime.strptime(value, "%Y-%m-%d").date()
    return value


def _column_failures(column, values, rules):
    """Check one column's values against its rules and return one reason list per value."""
    kind = rules.get("type", "str")
    out = [[] for _ in values]
    for i, value in enumerate(values):
        v = value.strip()
        if not v:
            # an empty value only breaks "required"; the other rules have nothing to test
            if rules.get("required"):
                out[i].append(f"{column} missing")
            continue
        try:
            parsed = _parse(v, kind)
        except ValueError:
            # a value of the wrong type cannot be compared with min/max, so skip the rest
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
