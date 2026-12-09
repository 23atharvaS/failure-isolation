"""
test_dataset.py

Project: Failure Isolation in Linked Datasets
Course: AAI/CPE/EE 551
Authors: Atharva Sawant, Kevin Mudaliar, Drishti Parekh
Date: December 2026

Tests for dataset.py: failures flow from parent to child rows with the
right roots, plus len(), str() and [] on LinkedDataset and str() on RowResult.
"""
from pathlib import Path

import pandas as pd

from failiso.config import Link
from failiso.dataset import LinkedDataset, RowResult
from failiso.table import LinkedTable

EMAIL = {"email": {"required": True}}


def run(spec):
    """Isolate a dataset built in memory and return {name: [(status, roots) per row]}.

    spec: {name: (key, [(link_column, parent), ...], column_rules, rows)}.
    """
    tables = {name: LinkedTable(name, Path(f"{name}.csv"), key, [Link(c, to) for c, to in links], columns)
              for name, (key, links, columns, rows) in spec.items()}
    for name, (_, _, _, rows) in spec.items():
        # set the rows directly so these tests need no CSV files
        tables[name].frame = pd.DataFrame(rows, dtype=str)
    results = LinkedDataset(tables).isolate()
    return {name: [(r.status, r.roots) for r in rows] for name, rows in results.items()}


def shop(customers, orders, payments, order_rules=None):
    """Isolate a customers -> orders -> payments store built from the given rows."""
    return run({
        "customers": ("customer_id", [], EMAIL, customers),
        "orders": ("order_id", [("customer_id", "customers")], order_rules or {}, orders),
        "payments": ("payment_id", [("order_id", "orders")], {}, payments),
    })


def test_bad_customer_isolates_orders_and_payments():
    """A failed customer isolates its orders and their payments, root shown at every level."""
    out = shop(
        customers=[{"customer_id": "1", "email": ""}, {"customer_id": "2", "email": "b@x.com"}],
        orders=[{"order_id": "10", "customer_id": "1"}, {"order_id": "11", "customer_id": "2"}],
        payments=[{"payment_id": "100", "order_id": "10"}, {"payment_id": "101", "order_id": "11"}],
    )
    root = "customers:1 (email missing)"
    assert out["customers"] == [("failed", [root]), ("clean", [])]
    assert out["orders"] == [("isolated", [root]), ("clean", [])]
    assert out["payments"] == [("isolated", [root]), ("clean", [])]


def test_isolated_rows_get_the_dependency_reason():
    """Failed rows keep their own reason; isolated rows say they depend on a failed record."""
    tables = {
        "p": LinkedTable("p", Path("p.csv"), "id", [], EMAIL),
        "c": LinkedTable("c", Path("c.csv"), "id", [Link("p_id", "p")], {}),
    }
    tables["p"].frame = pd.DataFrame([{"id": "1", "email": ""}], dtype=str)
    tables["c"].frame = pd.DataFrame([{"id": "5", "p_id": "1"}], dtype=str)
    results = LinkedDataset(tables).isolate()
    assert results["p"][0].reasons == ["email missing"]
    assert results["c"][0].reasons == ["depends on failed record"]


def test_broken_link_is_a_root_failure():
    """An order pointing to a missing customer fails itself and isolates its payments."""
    out = shop(
        customers=[{"customer_id": "1", "email": "a@x.com"}],
        orders=[{"order_id": "10", "customer_id": "9"}],
        payments=[{"payment_id": "100", "order_id": "10"}],
    )
    root = "orders:10 (broken link customer_id -> customers)"
    assert out["orders"] == [("failed", [root])]
    assert out["payments"] == [("isolated", [root])]


def test_row_with_two_bad_parents_lists_both_roots():
    """A row linked to two bad parents lists both roots."""
    out = run({
        "customers": ("customer_id", [], EMAIL, [{"customer_id": "1", "email": ""}]),
        "products": ("product_id", [], {"price": {"type": "float"}},
                     [{"product_id": "7", "price": "abc"}]),
        "orders": ("order_id", [("customer_id", "customers"), ("product_id", "products")], {},
                   [{"order_id": "10", "customer_id": "1", "product_id": "7"}]),
    })
    assert out["orders"] == [("isolated", ["customers:1 (email missing)", "products:7 (price not float)"])]


def test_duplicate_parent_key_isolates_children():
    """Children of a duplicated parent key are isolated."""
    out = shop(
        customers=[{"customer_id": "1", "email": "a@x.com"}, {"customer_id": "1", "email": "b@x.com"}],
        orders=[{"order_id": "10", "customer_id": "1"}],
        payments=[{"payment_id": "100", "order_id": "10"}],
    )
    root = "customers:1 (duplicate key)"
    assert out["customers"] == [("failed", [root]), ("failed", [root])]
    assert out["orders"] == [("isolated", [root])]
    assert out["payments"] == [("isolated", [root])]


def test_empty_optional_link_stays_clean():
    """An empty, optional link column does not make a row bad."""
    out = shop(
        customers=[{"customer_id": "1", "email": "a@x.com"}],
        orders=[{"order_id": "10", "customer_id": ""}],
        payments=[{"payment_id": "100", "order_id": "10"}],
    )
    assert out["orders"] == [("clean", [])]
    assert out["payments"] == [("clean", [])]


def test_own_failure_wins_over_bad_parent():
    """A row with its own failure is failed (its own root), not isolated."""
    out = shop(
        customers=[{"customer_id": "1", "email": ""}],
        orders=[{"order_id": "10", "customer_id": "1", "amount": "abc"}],
        payments=[{"payment_id": "100", "order_id": "10"}],
        order_rules={"amount": {"type": "float"}},
    )
    assert out["orders"] == [("failed", ["orders:10 (amount not float)"])]
    assert out["payments"] == [("isolated", ["orders:10 (amount not float)"])]


def test_failed_row_without_key_uses_line_number():
    """A failed row with no key is named by its CSV line number."""
    out = shop(
        customers=[{"customer_id": "1", "email": "a@x.com"}, {"customer_id": "", "email": "b@x.com"}],
        orders=[{"order_id": "10", "customer_id": "1"}],
        payments=[{"payment_id": "100", "order_id": "10"}],
    )
    assert out["customers"][1] == ("failed", ["customers:row 3 (customer_id missing)"])


def test_dataset_len_str_and_getitem(project):
    """len() counts all rows, [] returns a table, str() lists tables parents first."""
    cfg = project({
        "orders": {"rows": [{"order_id": "10", "customer_id": "1"}, {"order_id": "11", "customer_id": "1"}],
                   "key": "order_id", "links": [{"column": "customer_id", "to": "customers"}]},
        "customers": {"rows": [{"customer_id": "1"}], "key": "customer_id"},
    })
    dataset = LinkedDataset.from_config(cfg)
    assert len(dataset) == 0
    dataset.load()
    assert len(dataset) == 3
    assert dataset["orders"].name == "orders"
    assert str(dataset) == ("customers: 1 rows, key customer_id, links none\n"
                            "orders: 2 rows, key order_id, links customer_id -> customers")


def test_row_result_str():
    """RowResult prints its status, reasons and roots."""
    assert str(RowResult("clean")) == "clean"
    failed = RowResult("failed", ["email missing", "duplicate key"], ["customers:5 (email missing, duplicate key)"])
    assert str(failed) == "failed: email missing; duplicate key (root: customers:5 (email missing, duplicate key))"
    isolated = RowResult("isolated", ["depends on failed record"], ["a:1 (x missing)", "b:2 (y missing)"])
    assert str(isolated) == "isolated: depends on failed record (root: a:1 (x missing); b:2 (y missing))"
