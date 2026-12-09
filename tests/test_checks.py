"""
test_checks.py

Project: Failure Isolation in Linked Datasets
Course: AAI/CPE/EE 551
Authors: Atharva Sawant, Kevin Mudaliar, Drishti Parekh
Date: December 2026

Tests for checks.py: each test triggers one kind of row failure (missing
value, wrong type, min/max, allowed, regex, unique, duplicate key) on a tiny table.
"""
from pathlib import Path

import pandas as pd
import pytest

from failiso.checks import row_failures
from failiso.table import LinkedTable


def fails(rows, columns=None):
    """Run row_failures on a table with key "id" built from rows and column rules."""
    df = pd.DataFrame(rows, dtype=str)
    return row_failures(LinkedTable("t", Path("t.csv"), "id", [], columns or {}), df)


def test_clean_rows_have_no_failures():
    """A row that meets every rule gets an empty reason list."""
    assert fails([{"id": "1", "x": "5"}], {"x": {"type": "int", "min": 0}}) == [[]]


def test_required_value_missing():
    """A blank value in a required column is reported as missing."""
    assert fails([{"id": "1", "x": "  "}], {"x": {"required": True}}) == [["x missing"]]


def test_empty_optional_value_skips_rules():
    """An empty optional value is not checked against type, min, regex or allowed."""
    rules = {"x": {"type": "int", "min": 0, "regex": r"\d+", "allowed": ["1"]}}
    assert fails([{"id": "1", "x": ""}], rules) == [[]]


@pytest.mark.parametrize("kind, value", [
    ("int", "1.5"), ("int", "abc"), ("float", "abc"), ("float", "nan"),
    ("date", "2026-13-01"), ("date", "01/02/2026"),
])
def test_wrong_type(kind, value):
    """Values that cannot be parsed as the declared type are reported."""
    assert fails([{"id": "1", "x": value}], {"x": {"type": kind}}) == [[f"x not {kind}"]]


def test_good_values_for_each_type():
    """Valid int, float and date values pass, even with spaces around them."""
    rows = [{"id": "1", "a": " 7 ", "b": "2.5", "c": "2026-02-28"}]
    rules = {"a": {"type": "int"}, "b": {"type": "float"}, "c": {"type": "date"}}
    assert fails(rows, rules) == [[]]


def test_min_and_max():
    """Bounds are inclusive: below min and above max fail, the bound itself passes."""
    rows = [{"id": "1", "x": "-1"}, {"id": "2", "x": "11"}, {"id": "3", "x": "10"}]
    assert fails(rows, {"x": {"type": "float", "min": 0, "max": 10}}) == [
        ["x below min 0"], ["x above max 10"], [],
    ]


def test_allowed():
    """A value outside the allowed list fails."""
    rows = [{"id": "1", "x": "paid"}, {"id": "2", "x": "lost"}]
    assert fails(rows, {"x": {"allowed": ["paid", "pending"]}}) == [[], ["x not allowed"]]


def test_regex_must_match_whole_value():
    """The regex must match the whole value, not just part of it."""
    rows = [{"id": "1", "x": "a@b.com"}, {"id": "2", "x": "a@b.com!"}]
    assert fails(rows, {"x": {"regex": r".+@.+\.com"}}) == [[], ["x bad format"]]


def test_unique_ignores_empty_values():
    """Every copy of a repeated value fails; repeated empty values do not."""
    rows = [{"id": "1", "x": "a"}, {"id": "2", "x": "a"}, {"id": "3", "x": "b"},
            {"id": "4", "x": ""}, {"id": "5", "x": ""}]
    assert fails(rows, {"x": {"unique": True}}) == [["x not unique"], ["x not unique"], [], [], []]


def test_duplicate_key_fails_every_copy():
    """All rows sharing a key fail, not just the second one."""
    rows = [{"id": "1"}, {"id": "1"}, {"id": "2"}]
    assert fails(rows) == [["duplicate key"], ["duplicate key"], []]


def test_empty_key_is_missing_even_if_config_says_optional():
    """A key is always required, whatever the config says."""
    assert fails([{"id": ""}], {"id": {"required": False}}) == [["id missing"]]


def test_rules_on_the_key_column_apply():
    """Column rules given for the key column are still checked."""
    assert fails([{"id": "x"}], {"id": {"type": "int"}}) == [["id not int"]]


def test_several_failures_on_one_row_are_all_listed():
    """A row with two problems lists both reasons."""
    rows = [{"id": "1", "x": "", "y": "-3"}]
    rules = {"x": {"required": True}, "y": {"type": "int", "min": 0}}
    assert fails(rows, rules) == [["x missing", "y below min 0"]]
