"""
test_table.py

Project: Failure Isolation in Linked Datasets
Course: AAI/CPE/EE 551
Authors: Atharva Sawant, Kevin Mudaliar, Drishti Parekh
Date: December 2026

Tests for table.py: loading a CSV as text, errors for a missing file or
missing columns, len(), str() and the key index of a LinkedTable.
"""
import pandas as pd
import pytest

from failiso.config import ConfigError, Link, load_config
from failiso.table import LinkedTable


def test_reads_every_value_as_text(project):
    """Values are read as text: leading zeros stay and "NA" is not turned into a missing value."""
    cfg = project({"a": {"rows": [{"id": "007", "note": ""}, {"id": "8", "note": "NA"}], "key": "id"}})
    df = load_config(cfg)["a"].load()
    assert df["id"].tolist() == ["007", "8"]
    assert df["note"].tolist() == ["", "NA"]


def test_missing_file(project):
    """load() raises ConfigError when the CSV file is missing."""
    cfg = project({"a": {"rows": [{"id": "1"}], "key": "id"}})
    (cfg.parent / "a.csv").unlink()
    with pytest.raises(ConfigError, match="file not found"):
        load_config(cfg)["a"].load()


def test_latin1_csv_reports_its_encoding(tmp_path):
    """A Latin-1 CSV names the file and encoding problem instead of failing in pandas."""
    path = tmp_path / "latin1.csv"
    path.write_bytes("id,name\n1,café\n".encode("latin-1"))
    table = LinkedTable("people", path, "id")
    with pytest.raises(ConfigError) as error:
        table.load()
    assert str(path) in str(error.value)
    assert "not UTF-8" in str(error.value)


def test_rule_column_not_in_csv(project):
    """load() raises ConfigError when a rule names a column that is not in the CSV."""
    cfg = project({"a": {"rows": [{"id": "1"}], "key": "id", "columns": {"email": {"required": True}}}})
    with pytest.raises(ConfigError, match=r"not in CSV: \['email'\]"):
        load_config(cfg)["a"].load()


def test_key_and_link_columns_must_exist(project):
    """load() raises ConfigError when the key column or a link column is not in the CSV."""
    cfg = project({
        "p": {"rows": [{"id": "1"}], "key": "pid"},
        "c": {"rows": [{"id": "1"}], "key": "id", "links": [{"column": "p_id", "to": "p"}]},
    })
    tables = load_config(cfg)
    # Check that load() fails when the key "pid" is missing from the CSV file.
    with pytest.raises(ConfigError, match=r"not in CSV: \['pid'\]"):
        tables["p"].load()
    # Check that load() fails when the key column exists but the link column "p_id" is missing.
    with pytest.raises(ConfigError, match=r"table 'c'.*not in CSV: \['p_id'\]"):
        tables["c"].load()


def test_len_and_str_before_and_after_load(project):
    """len() and str() show 0 rows / not loaded before load(), and the row count after."""
    cfg = project({
        "customers": {"rows": [{"customer_id": "1"}, {"customer_id": "2"}], "key": "customer_id"},
        "orders": {"rows": [{"order_id": "10", "customer_id": "1"}], "key": "order_id",
                   "links": [{"column": "customer_id", "to": "customers"}]},
    })
    tables = load_config(cfg)
    orders = tables["orders"]
    assert len(orders) == 0
    assert str(orders) == "orders: not loaded, key order_id, links customer_id -> customers"
    orders.load()
    assert len(orders) == 1
    assert str(orders) == "orders: 1 rows, key order_id, links customer_id -> customers"
    tables["customers"].load()
    assert str(tables["customers"]) == "customers: 2 rows, key customer_id, links none"


def test_key_index_groups_duplicate_keys():
    """key_index maps each stripped key to all of its row indexes."""
    table = LinkedTable("a", "a.csv", "id", [Link("p_id", "p")], {})
    table.frame = pd.DataFrame([{"id": "1"}, {"id": " 2 "}, {"id": "1"}], dtype=str)
    assert table.key_index() == {"1": [0, 2], "2": [1]}
