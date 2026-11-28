"""Write demo CSVs with planted bad rows, plus expected.json.

Run: python sample/make_sample.py [out_dir]   (default: this folder)
"""
import csv
import json
import random
import sys
from pathlib import Path

STATUSES = ["paid", "pending", "refunded"]
METHODS = ["card", "upi", "netbanking"]


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def split(rows, key, planted, link_column, bad_parents):
    failed = sorted((r[key] for r in rows if r[key] in planted), key=int)
    isolated = sorted((r[key] for r in rows if r[key] not in planted and r[link_column] in bad_parents), key=int)
    return {"failed": failed, "isolated": isolated}


def write_sample(out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(7)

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
    bad_order_ids = set(expected["orders"]["failed"]) | set(expected["orders"]["isolated"])
    expected["payments"] = split(payments, "payment_id", bad_payments, "order_id", bad_order_ids)

    write_csv(out_dir / "customers.csv", customers)
    write_csv(out_dir / "orders.csv", orders)
    write_csv(out_dir / "payments.csv", payments)
    (out_dir / "expected.json").write_text(json.dumps(expected, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    write_sample(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
