"""
test_sample.py

Project: Failure Isolation in Linked Datasets
Course: AAI/CPE/EE 551
Authors: Atharva Sawant, Kevin Mudaliar, Drishti Parekh
Date: December 2026

End-to-end test on the sample data: the tool must quarantine exactly the
rows planted in sample/make_sample.py, no more and no fewer.
"""
import json
import runpy
import shutil
from pathlib import Path

import pandas as pd

from failiso.__main__ import main

SAMPLE = Path(__file__).resolve().parents[1] / "sample"
KEYS = {"customers": "customer_id", "orders": "order_id", "payments": "payment_id"}


def test_sample_quarantines_exactly_the_planted_rows(tmp_path):
    """Every planted bad row fails and exactly the expected dependants are isolated."""
    runpy.run_path(str(SAMPLE / "make_sample.py"))["write_sample"](tmp_path)
    shutil.copy(SAMPLE / "config.json", tmp_path / "config.json")
    out = tmp_path / "results"

    assert main(["run", str(tmp_path / "config.json"), "--out", str(out)]) == 1

    expected = json.loads((tmp_path / "expected.json").read_text(encoding="utf-8"))
    for name, key in KEYS.items():
        q = pd.read_csv(out / "quarantine" / f"{name}.csv", dtype=str, keep_default_na=False)
        for status in ("failed", "isolated"):
            got = sorted(q.loc[q["_status"] == status, key].tolist(), key=int)
            assert got == expected[name][status], f"{name} {status}"
    assert expected["orders"]["isolated"], "sample should isolate some orders"
    assert expected["payments"]["isolated"], "sample should isolate some payments"


def test_committed_sample_matches_generator(tmp_path):
    """The committed sample files match what make_sample.py writes."""
    runpy.run_path(str(SAMPLE / "make_sample.py"))["write_sample"](tmp_path)
    assert json.loads((tmp_path / "expected.json").read_text(encoding="utf-8")) == \
        json.loads((SAMPLE / "expected.json").read_text(encoding="utf-8"))
