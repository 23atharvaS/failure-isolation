from pathlib import Path

import pandas as pd
import pytest

from failiso.checks import row_failures
from failiso.table import LinkedTable


def fails(rows, columns=None):
    df = pd.DataFrame(rows, dtype=str)
    return row_failures(LinkedTable("t", Path("t.csv"), "id", [], columns or {}), df)


def test_clean_rows_have_no_failures():
    assert fails([{"id": "1", "x": "5"}], {"x": {"type": "int", "min": 0}}) == [[]]


def test_required_value_missing():
    assert fails([{"id": "1", "x": "  "}], {"x": {"required": True}}) == [["x missing"]]


def test_empty_optional_value_skips_rules():
    rules = {"x": {"type": "int", "min": 0, "regex": r"\d+", "allowed": ["1"]}}
    assert fails([{"id": "1", "x": ""}], rules) == [[]]


@pytest.mark.parametrize("kind, value", [
    ("int", "1.5"), ("int", "abc"), ("float", "abc"), ("float", "nan"),
    ("date", "2026-13-01"), ("date", "01/02/2026"),
])
def test_wrong_type(kind, value):
    assert fails([{"id": "1", "x": value}], {"x": {"type": kind}}) == [[f"x not {kind}"]]


def test_good_values_for_each_type():
    rows = [{"id": "1", "a": " 7 ", "b": "2.5", "c": "2026-02-28"}]
    rules = {"a": {"type": "int"}, "b": {"type": "float"}, "c": {"type": "date"}}
    assert fails(rows, rules) == [[]]


def test_min_and_max():
    rows = [{"id": "1", "x": "-1"}, {"id": "2", "x": "11"}, {"id": "3", "x": "10"}]
    assert fails(rows, {"x": {"type": "float", "min": 0, "max": 10}}) == [
        ["x below min 0"], ["x above max 10"], [],
    ]


def test_allowed():
    rows = [{"id": "1", "x": "paid"}, {"id": "2", "x": "lost"}]
    assert fails(rows, {"x": {"allowed": ["paid", "pending"]}}) == [[], ["x not allowed"]]


def test_regex_must_match_whole_value():
    rows = [{"id": "1", "x": "a@b.com"}, {"id": "2", "x": "a@b.com!"}]
    assert fails(rows, {"x": {"regex": r".+@.+\.com"}}) == [[], ["x bad format"]]


def test_unique_ignores_empty_values():
    rows = [{"id": "1", "x": "a"}, {"id": "2", "x": "a"}, {"id": "3", "x": "b"},
            {"id": "4", "x": ""}, {"id": "5", "x": ""}]
    assert fails(rows, {"x": {"unique": True}}) == [["x not unique"], ["x not unique"], [], [], []]


def test_duplicate_key_fails_every_copy():
    rows = [{"id": "1"}, {"id": "1"}, {"id": "2"}]
    assert fails(rows) == [["duplicate key"], ["duplicate key"], []]


def test_empty_key_is_missing_even_if_config_says_optional():
    assert fails([{"id": ""}], {"id": {"required": False}}) == [["id missing"]]


def test_rules_on_the_key_column_apply():
    assert fails([{"id": "x"}], {"id": {"type": "int"}}) == [["id not int"]]


def test_several_failures_on_one_row_are_all_listed():
    rows = [{"id": "1", "x": "", "y": "-3"}]
    rules = {"x": {"required": True}, "y": {"type": "int", "min": 0}}
    assert fails(rows, rules) == [["x missing", "y below min 0"]]
