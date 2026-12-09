"""
make_sample.py

Project: Failure Isolation in Linked Datasets
Course: AAI/CPE/EE 551
Authors: Atharva Sawant, Kevin Mudaliar, Drishti Parekh
Date: December 2026

Builds the synthetic demo data of a small online store: customers.csv
(50 rows), orders.csv (150 rows) and payments.csv (200 rows), linked
customers -> orders -> payments. A fixed random seed makes the files the same
on every run. Known bad rows are planted on purpose (every failure type at
least once), and expected.json lists exactly which rows should fail and which
should be isolated, so the tests can check the tool's answer.

Run: python sample/make_sample.py [out_dir]   (default: this folder)
"""
import csv
import json
import random
import sys
from pathlib import Path

# must match the "allowed" lists in config.json, or every row would fail
STATUSES = ["paid", "pending", "refunded"]
METHODS = ["card", "upi", "netbanking"]


def write_csv(path, rows):
    """Write a list of row dicts to a CSV file with a header line."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def split(rows, key, planted, link_column, bad_parents):
    """Expected keys for one table: planted rows fail, other rows that link to a bad parent are isolated."""
    failed = sorted((r[key] for r in rows if r[key] in planted), key=int)
    isolated = sorted((r[key] for r in rows if r[key] not in planted and r[link_column] in bad_parents), key=int)
    return {"failed": failed, "isolated": isolated}


def write_sample(out_dir):
    """Write the three CSVs and expected.json into out_dir."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(7)  # fixed seed: the committed files and the tests must match

    customers = [
        {"customer_id": str(i), "name": f"Customer {i}", "email": f"user{i}@example.com",
         "signup_date": f"2025-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"}
        for i in range(1, 50)
    ]
    customers[4]["email"] = ""                        # 5: required value missing
    customers[8]["email"] = "not-an-email"            # 9: regex
    customers[19]["signup_date"] = "2025-13-01"       # 20: not a date
    customers[30]["email"] = customers[29]["email"]   # 30 and 31: email not unique
    customers.append({**customers[11], "name": "Customer 12 copy", "email": "copy12@example.com"})  # 12 twice
    bad_customers = {"5", "9", "12", "20", "30", "31"}

    orders = [
        {"order_id": str(i), "customer_id": str(rng.randint(1, 49)),
         "amount": f"{rng.uniform(5, 500):.2f}", "status": rng.choice(STATUSES),
         "order_date": f"2026-{rng.randint(1, 10):02d}-{rng.randint(1, 28):02d}"}
        for i in range(1, 151)
    ]
    orders[9]["customer_id"] = "999"   # 10: broken link
    orders[19]["amount"] = "abc"       # 20: not a float
    orders[29]["amount"] = "-5"        # 30: below min
    orders[39]["status"] = "lost"      # 40: not allowed
    bad_orders = {"10", "20", "30", "40"}

    payments = [
        {"payment_id": str(i), "order_id": str(rng.randint(1, 150)),
         "amount": f"{rng.uniform(5, 500):.2f}", "method": rng.choice(METHODS)}
        for i in range(1, 201)
    ]
    payments[4]["order_id"] = ""       # 5: required link missing
    payments[14]["amount"] = "25000"   # 15: above max
    bad_payments = {"5", "15"}

    expected = {
        "customers": {"failed": sorted((c["customer_id"] for c in customers
                                        if c["customer_id"] in bad_customers), key=int),
                      "isolated": []},
        "orders": split(orders, "order_id", bad_orders, "customer_id", bad_customers),
    }
    # a payment is isolated by a failed order and also by an order that was itself isolated
    bad_order_ids = set(expected["orders"]["failed"]) | set(expected["orders"]["isolated"])
    expected["payments"] = split(payments, "payment_id", bad_payments, "order_id", bad_order_ids)

    write_csv(out_dir / "customers.csv", customers)
    write_csv(out_dir / "orders.csv", orders)
    write_csv(out_dir / "payments.csv", payments)
    (out_dir / "expected.json").write_text(json.dumps(expected, indent=2) + "\n", encoding="utf-8")


# lets the file be run as a script and also imported by the tests without writing files
if __name__ == "__main__":
    write_sample(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
