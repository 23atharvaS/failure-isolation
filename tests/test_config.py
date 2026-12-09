"""
test_config.py

Project: Failure Isolation in Linked Datasets
Course: AAI/CPE/EE 551
Authors: Atharva Sawant, Kevin Mudaliar, Drishti Parekh
Date: December 2026

Tests for config.py: a good config is loaded into LinkedTable objects,
parents are ordered first, every kind of bad config raises ConfigError, and
Link supports == and str().
"""
import pytest

from failiso.config import ConfigError, Link, load_config, table_order


def test_loads_tables_and_resolves_paths(project):
    """Config fields end up on LinkedTable objects; paths are relative to the config."""
    cfg = project({
        "customers": {"rows": [{"customer_id": "1"}], "key": "customer_id"},
        "orders": {
            "rows": [{"order_id": "1", "customer_id": "1"}],
            "key": "order_id",
            "links": [{"column": "customer_id", "to": "customers"}],
            "columns": {"order_id": {"type": "int"}},
        },
    })
    tables = load_config(cfg)
    assert tables["orders"].path == cfg.parent / "orders.csv"
    assert tables["orders"].key == "order_id"
    assert tables["orders"].links[0].column == "customer_id"
    assert tables["orders"].links[0].to == "customers"
    assert tables["orders"].columns == {"order_id": {"type": "int"}}
    assert tables["customers"].links == []


def test_order_puts_parents_first(project):
    """table_order puts customers before orders before payments."""
    cfg = project({
        "payments": {"rows": [{"payment_id": "1", "order_id": "1"}], "key": "payment_id",
                     "links": [{"column": "order_id", "to": "orders"}]},
        "orders": {"rows": [{"order_id": "1", "customer_id": "1"}], "key": "order_id",
                   "links": [{"column": "customer_id", "to": "customers"}]},
        "customers": {"rows": [{"customer_id": "1"}], "key": "customer_id"},
    })
    assert table_order(load_config(cfg)) == ["customers", "orders", "payments"]


@pytest.mark.parametrize("spec, message", [
    ({"a": {"rows": [{"id": "1"}], "key": "id", "links": [{"column": "id", "to": "b"}]}},
     "unknown table 'b'"),
    ({"a": {"rows": [{"id": "1", "b_id": "1"}], "key": "id", "links": [{"column": "b_id", "to": "b"}]},
      "b": {"rows": [{"id": "1", "a_id": "1"}], "key": "id", "links": [{"column": "a_id", "to": "a"}]}},
     "cycle"),
    ({"a": {"rows": [{"id": "1"}]}}, "'key' is required"),
    ({"a": {"rows": [{"id": "1"}], "key": "id", "links": [{"to": "a"}]}}, "each link needs"),
    ({"a": {"rows": [{"id": "1"}], "key": "id", "columns": {"id": {"colour": "red"}}}}, "unknown rule"),
    ({"a": {"rows": [{"id": "1"}], "key": "id", "columns": {"id": {"type": "bool"}}}}, "type must be one of"),
    ({"a": {"rows": [{"id": "1"}], "key": "id", "columns": {"id": {"min": 0}}}}, "needs type int or float"),
    ({"a": {"rows": [{"id": "1"}], "key": "id", "columns": {"id": {"required": "yes"}}}}, "must be true or false"),
    ({"a": {"rows": [{"id": "1"}], "key": "id", "columns": {"id": {"allowed": "x"}}}}, "must be a list"),
    ({"a": {"rows": [{"id": "1"}], "key": "id", "columns": {"id": {"regex": "("}}}}, "not a valid pattern"),
])
def test_bad_config_is_rejected(project, spec, message):
    """Each kind of bad config raises ConfigError with a message naming the problem."""
    with pytest.raises(ConfigError, match=message):
        load_config(project(spec))


def test_invalid_json(tmp_path):
    """A config that is not JSON raises ConfigError."""
    path = tmp_path / "config.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(ConfigError, match="not valid JSON"):
        load_config(path)


def test_missing_tables(tmp_path):
    """A config without tables raises ConfigError."""
    path = tmp_path / "config.json"
    path.write_text('{"tables": {}}', encoding="utf-8")
    with pytest.raises(ConfigError, match="non-empty 'tables'"):
        load_config(path)


def test_missing_config_file(tmp_path):
    """A config path that does not exist raises ConfigError."""
    with pytest.raises(ConfigError, match="cannot read config"):
        load_config(tmp_path / "nope.json")


def test_link_equality_and_str():
    """Links compare equal by column and target table and print as "column -> table"."""
    assert Link("customer_id", "customers") == Link("customer_id", "customers")
    assert Link("customer_id", "customers") != Link("customer_id", "people")
    assert Link("customer_id", "customers") != "customer_id -> customers"
    assert str(Link("customer_id", "customers")) == "customer_id -> customers"


def test_links_are_built_from_config(project):
    """Link objects built from the config equal the ones we expect."""
    cfg = project({
        "customers": {"rows": [{"customer_id": "1"}], "key": "customer_id"},
        "orders": {"rows": [{"order_id": "1", "customer_id": "1"}], "key": "order_id",
                   "links": [{"column": "customer_id", "to": "customers"}]},
    })
    assert load_config(cfg)["orders"].links == [Link("customer_id", "customers")]
