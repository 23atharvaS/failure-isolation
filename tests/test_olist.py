"""
test_olist.py

Project: Failure Isolation in Linked Datasets
Course: AAI/CPE/EE 551
Authors: Atharva Sawant, Kevin Mudaliar, Drishti Parekh
Date: December 2026

End-to-end tests on the real Olist subset in data/olist/: the program runs on
real data, writes the clean and quarantine CSVs, and catches the real problem
rows that the subset keeps on purpose.
"""
from pathlib import Path

import pandas as pd

from failiso.__main__ import main

OLIST = Path(__file__).resolve().parents[1] / "data" / "olist"
TABLES = ["customers", "orders", "payments"]


def read(path):
    """Read a CSV as text, the same way the program does."""
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def test_olist_run_writes_clean_and_quarantine(tmp_path):
    """The run exits with 1 (problems found) and splits every input row into clean or quarantine."""
    out = tmp_path / "results"
    assert main(["run", str(OLIST / "config.json"), "--out", str(out)]) == 1
    assert (out / "report.md").exists()
    for name in TABLES:
        clean = read(out / "clean" / f"{name}.csv")
        quarantine = read(out / "quarantine" / f"{name}.csv")
        # no row may be lost or written twice
        assert len(clean) + len(quarantine) == len(read(OLIST / f"{name}.csv")), name


def test_olist_catches_the_real_problems(tmp_path):
    """Unapproved orders and bad payments fail, and payments of unapproved orders are isolated."""
    out = tmp_path / "results"
    main(["run", str(OLIST / "config.json"), "--out", str(out)])
    orders = read(out / "quarantine" / "orders.csv")
    payments = read(out / "quarantine" / "payments.csv")

    assert set(orders["_reason"]) == {"order_approved_at missing"}
    failed = payments[payments["_status"] == "failed"]
    assert set(failed["_reason"]) == {"payment_type not allowed", "payment_installments below min 1"}
    isolated = payments[payments["_status"] == "isolated"]
    assert len(isolated) > 0
    # every isolated payment points back to one of the failed orders
    assert isolated["_root"].str.startswith("orders:").all()
