"""
conftest.py

Project: Failure Isolation in Linked Datasets
Course: AAI/CPE/EE 551
Authors: Atharva Sawant, Kevin Mudaliar, Drishti Parekh
Date: December 2026

Shared pytest fixture: writes tiny CSV files and a config.json into a
temporary folder, so each test builds exactly the data it needs.
"""
import csv
import json

import pytest


@pytest.fixture
def project(tmp_path):
    """Write tiny CSVs plus config.json into tmp_path and return the config path."""

    def build(spec):
        """spec: {table: {"rows": [row dicts], plus any config fields like key, links, columns}}."""
        config = {"tables": {}}
        for name, table in spec.items():
            table = dict(table)
            rows = table.pop("rows")
            with open(tmp_path / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            config["tables"][name] = {"file": f"{name}.csv", **table}
        path = tmp_path / "config.json"
        path.write_text(json.dumps(config), encoding="utf-8")
        return path

    return build
