"""Load the JSON config and check it is valid."""
import json
import re
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

TYPES = {"int", "float", "str", "date"}
RULES = {"type", "required", "min", "max", "unique", "allowed", "regex"}


class ConfigError(Exception):
    pass


class Link:
    def __init__(self, column, to):
        self.column = column
        self.to = to

    def __eq__(self, other):
        if not isinstance(other, Link):
            return NotImplemented
        return (self.column, self.to) == (other.column, other.to)

    def __str__(self):
        return f"{self.column} -> {self.to}"


def load_config(config_path):
    from .table import LinkedTable  # imported here because table.py imports ConfigError from this module

    config_path = Path(config_path)
    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    except OSError as e:
        raise ConfigError(f"cannot read config {config_path}: {e}")
    except json.JSONDecodeError as e:
        raise ConfigError(f"config is not valid JSON: {e}")
    if not isinstance(raw, dict) or not isinstance(raw.get("tables"), dict) or not raw["tables"]:
        raise ConfigError("config needs a non-empty 'tables' object")

    tables = {}
    for name, t in raw["tables"].items():
        if not isinstance(t, dict):
            raise ConfigError(f"table '{name}': must be an object")
        for required in ("file", "key"):
            if not isinstance(t.get(required), str) or not t[required]:
                raise ConfigError(f"table '{name}': '{required}' is required")
        if not isinstance(t.get("links", []), list):
            raise ConfigError(f"table '{name}': 'links' must be a list")
        links = []
        for link in t.get("links", []):
            if not isinstance(link, dict) or not isinstance(link.get("column"), str) \
                    or not isinstance(link.get("to"), str):
                raise ConfigError(f"table '{name}': each link needs 'column' and 'to'")
            links.append(Link(link["column"], link["to"]))
        columns = t.get("columns", {})
        if not isinstance(columns, dict):
            raise ConfigError(f"table '{name}': 'columns' must be an object")
        for column, rules in columns.items():
            _check_rules(name, column, rules)
        tables[name] = LinkedTable(name, config_path.parent / t["file"], t["key"], links, columns)

    for t in tables.values():
        for link in t.links:
            if link.to not in tables:
                raise ConfigError(f"table '{t.name}': link to unknown table '{link.to}'")
    table_order(tables)  # raises on a cycle
    return tables


def table_order(tables):
    """Table names with every parent before its children."""
    graph = {name: {link.to for link in t.links} for name, t in tables.items()}
    try:
        return list(TopologicalSorter(graph).static_order())
    except CycleError as e:
        raise ConfigError("links form a cycle: " + " -> ".join(e.args[1]))


def _check_rules(table, column, rules):
    where = f"table '{table}', column '{column}'"
    if not isinstance(rules, dict):
        raise ConfigError(f"{where}: rules must be an object")
    unknown = set(rules) - RULES
    if unknown:
        raise ConfigError(f"{where}: unknown rule(s) {sorted(unknown)}")
    kind = rules.get("type", "str")
    if kind not in TYPES:
        raise ConfigError(f"{where}: type must be one of {sorted(TYPES)}")
    for flag in ("required", "unique"):
        if flag in rules and not isinstance(rules[flag], bool):
            raise ConfigError(f"{where}: '{flag}' must be true or false")
    for bound in ("min", "max"):
        if bound in rules:
            if kind not in ("int", "float"):
                raise ConfigError(f"{where}: '{bound}' needs type int or float")
            if isinstance(rules[bound], bool) or not isinstance(rules[bound], (int, float)):
                raise ConfigError(f"{where}: '{bound}' must be a number")
    if "allowed" in rules and not isinstance(rules["allowed"], list):
        raise ConfigError(f"{where}: 'allowed' must be a list")
    if "regex" in rules:
        try:
            re.compile(rules["regex"])
        except (re.error, TypeError):
            raise ConfigError(f"{where}: 'regex' is not a valid pattern")
