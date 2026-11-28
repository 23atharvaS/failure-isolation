from pathlib import Path

import pandas as pd

from failiso.config import Link, Table
from failiso.propagate import isolate

EMAIL = {"email": {"required": True}}


def run(spec):
    """spec: {name: (key, [(link_column, parent), ...], column_rules, rows)} -> {name: [(status, roots)]}"""
    tables = {name: Table(name, Path(f"{name}.csv"), key, [Link(c, to) for c, to in links], columns)
              for name, (key, links, columns, rows) in spec.items()}
    frames = {name: pd.DataFrame(rows, dtype=str) for name, (_, _, _, rows) in spec.items()}
    results = isolate(tables, frames)
    return {name: [(r.status, r.roots) for r in rows] for name, rows in results.items()}


def shop(customers, orders, payments, order_rules=None):
    return run({
        "customers": ("customer_id", [], EMAIL, customers),
        "orders": ("order_id", [("customer_id", "customers")], order_rules or {}, orders),
        "payments": ("payment_id", [("order_id", "orders")], {}, payments),
    })


def test_bad_customer_isolates_orders_and_payments():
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
    tables = {
        "p": Table("p", Path("p.csv"), "id", [], EMAIL),
        "c": Table("c", Path("c.csv"), "id", [Link("p_id", "p")], {}),
    }
    frames = {
        "p": pd.DataFrame([{"id": "1", "email": ""}], dtype=str),
        "c": pd.DataFrame([{"id": "5", "p_id": "1"}], dtype=str),
    }
    results = isolate(tables, frames)
    assert results["p"][0].reasons == ["email missing"]
    assert results["c"][0].reasons == ["depends on failed record"]


def test_broken_link_is_a_root_failure():
    out = shop(
        customers=[{"customer_id": "1", "email": "a@x.com"}],
        orders=[{"order_id": "10", "customer_id": "9"}],
        payments=[{"payment_id": "100", "order_id": "10"}],
    )
    root = "orders:10 (broken link customer_id -> customers)"
    assert out["orders"] == [("failed", [root])]
    assert out["payments"] == [("isolated", [root])]


def test_row_with_two_bad_parents_lists_both_roots():
    out = run({
        "customers": ("customer_id", [], EMAIL, [{"customer_id": "1", "email": ""}]),
        "products": ("product_id", [], {"price": {"type": "float"}},
                     [{"product_id": "7", "price": "abc"}]),
        "orders": ("order_id", [("customer_id", "customers"), ("product_id", "products")], {},
                   [{"order_id": "10", "customer_id": "1", "product_id": "7"}]),
    })
    assert out["orders"] == [("isolated", ["customers:1 (email missing)", "products:7 (price not float)"])]


def test_duplicate_parent_key_isolates_children():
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
    out = shop(
        customers=[{"customer_id": "1", "email": "a@x.com"}],
        orders=[{"order_id": "10", "customer_id": ""}],
        payments=[{"payment_id": "100", "order_id": "10"}],
    )
    assert out["orders"] == [("clean", [])]
    assert out["payments"] == [("clean", [])]


def test_own_failure_wins_over_bad_parent():
    out = shop(
        customers=[{"customer_id": "1", "email": ""}],
        orders=[{"order_id": "10", "customer_id": "1", "amount": "abc"}],
        payments=[{"payment_id": "100", "order_id": "10"}],
        order_rules={"amount": {"type": "float"}},
    )
    assert out["orders"] == [("failed", ["orders:10 (amount not float)"])]
    assert out["payments"] == [("isolated", ["orders:10 (amount not float)"])]


def test_failed_row_without_key_uses_line_number():
    out = shop(
        customers=[{"customer_id": "1", "email": "a@x.com"}, {"customer_id": "", "email": "b@x.com"}],
        orders=[{"order_id": "10", "customer_id": "1"}],
        payments=[{"payment_id": "100", "order_id": "10"}],
    )
    assert out["customers"][1] == ("failed", ["customers:row 3 (customer_id missing)"])
