"""
make_subset.py

Project: Failure Isolation in Linked Datasets
Course: AAI/CPE/EE 551
Authors: Atharva Sawant, Kevin Mudaliar, Drishti Parekh
Date: December 2026

Builds the small real-data subset in data/olist/ from the full Olist Brazilian
E-Commerce dataset (Kaggle, CC BY-NC-SA 4.0). It keeps about 300 orders, the
customers who placed them and the payments made for them, linked
customers -> orders -> payments. The few real problem rows found in the full
data (orders never approved, payments with type "not_defined" or 0
installments) are always kept so the demo has something to catch.

The full download is too big for the repository, so it is not stored here.
To rebuild the subset, download and unzip the dataset, then run:
    python data/olist/make_subset.py <folder with the Olist CSV files>
"""
import random
import sys
from pathlib import Path

import pandas as pd

ORDERS_TO_SAMPLE = 300
UNAPPROVED_TO_KEEP = 10
SEED = 551


def read(folder, name):
    """Read one Olist CSV as text, so ids and zip codes keep their leading zeros."""
    return pd.read_csv(Path(folder) / name, dtype=str, keep_default_na=False)


def make_subset(raw_dir, out_dir):
    """Pick the orders, then keep only the customers and payments that belong to them."""
    customers = read(raw_dir, "olist_customers_dataset.csv")
    orders = read(raw_dir, "olist_orders_dataset.csv")
    payments = read(raw_dir, "olist_order_payments_dataset.csv")

    # the program needs one key column per table, and a payment is only unique
    # by order_id + payment_sequential, so the two are joined into payment_id
    payments.insert(0, "payment_id", payments["order_id"] + "-" + payments["payment_sequential"])

    bad_payments = payments[(payments["payment_type"] == "not_defined")
                            | (payments["payment_installments"].astype(int) < 1)]
    unapproved = orders[orders["order_approved_at"] == ""]

    rng = random.Random(SEED)
    keep = set(rng.sample(sorted(orders["order_id"]), ORDERS_TO_SAMPLE))
    keep |= set(bad_payments["order_id"])
    keep |= set(rng.sample(sorted(unapproved["order_id"]), UNAPPROVED_TO_KEEP))

    orders = orders[orders["order_id"].isin(keep)]
    customers = customers[customers["customer_id"].isin(orders["customer_id"])]
    payments = payments[payments["order_id"].isin(keep)]

    out_dir = Path(out_dir)
    for name, frame in [("customers", customers), ("orders", orders), ("payments", payments)]:
        frame.to_csv(out_dir / f"{name}.csv", index=False)
        print(f"{name}: {len(frame)} rows")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python data/olist/make_subset.py <folder with the Olist CSV files>")
    make_subset(sys.argv[1], Path(__file__).parent)
