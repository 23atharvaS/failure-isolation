"""
test_cli.py

Project: Failure Isolation in Linked Datasets
Course: AAI/CPE/EE 551
Authors: Atharva Sawant, Kevin Mudaliar, Drishti Parekh
Date: December 2026

Tests for the command line in __main__.py: exit codes 0, 1 and 2, that a
config error writes nothing, and that input files are never changed.
"""
import json
import subprocess
import sys
from pathlib import Path

from failiso.__main__ import main

REPO = Path(__file__).resolve().parents[1]


def shop(project, order_customer="1", customer_columns=None, link_to="customers"):
    """Write a customers -> orders store with one row each; the arguments plant one problem."""
    return project({
        "customers": {"rows": [{"customer_id": "1", "email": "a@x.com"}], "key": "customer_id",
                      "columns": customer_columns or {"email": {"required": True}}},
        "orders": {"rows": [{"order_id": "10", "customer_id": order_customer}], "key": "order_id",
                   "links": [{"column": "customer_id", "to": link_to}]},
    })


def run(cfg, out):
    """Run the command line on a config and return its exit code."""
    return main(["run", str(cfg), "--out", str(out)])


def test_all_clean_exits_0(project, tmp_path, capsys):
    """Clean data exits with 0, writes outputs and prints every table."""
    out = tmp_path / "results"
    assert run(shop(project), out) == 0
    assert (out / "clean" / "orders.csv").exists()
    assert not (out / "summary.json").exists()
    printed = capsys.readouterr().out
    assert "customers" in printed and "orders" in printed


def test_failures_exit_1(project, tmp_path):
    """A broken link exits with 1 and shows up as a root in report.md."""
    out = tmp_path / "results"
    assert run(shop(project, order_customer="9"), out) == 1
    assert "- orders:10 (broken link customer_id -> customers) -> nothing else" in \
        (out / "report.md").read_text(encoding="utf-8")


def test_cycle_exits_2_and_writes_nothing(project, tmp_path, capsys):
    """Links that form a cycle exit with 2 and leave no output folder."""
    cfg = project({"a": {"rows": [{"id": "1"}], "key": "id", "links": [{"column": "id", "to": "a"}]}})
    out = tmp_path / "results"
    assert run(cfg, out) == 2
    assert not out.exists()
    assert "config error" in capsys.readouterr().err


def test_unknown_table_exits_2(project, tmp_path):
    """A link to a table not in the config exits with 2."""
    out = tmp_path / "results"
    assert run(shop(project, link_to="people"), out) == 2
    assert not out.exists()


def test_missing_column_exits_2(project, tmp_path):
    """A rule on a column that is not in the CSV exits with 2."""
    out = tmp_path / "results"
    assert run(shop(project, customer_columns={"phone": {"required": True}}), out) == 2
    assert not out.exists()


def test_missing_csv_exits_2(project, tmp_path):
    """A CSV file that does not exist exits with 2."""
    cfg = shop(project)
    (tmp_path / "orders.csv").unlink()
    out = tmp_path / "results"
    assert run(cfg, out) == 2
    assert not out.exists()


def test_inputs_are_not_modified(project, tmp_path):
    """The tool never writes to the input CSV files."""
    cfg = shop(project, order_customer="9")
    before = (tmp_path / "orders.csv").read_bytes()
    run(cfg, tmp_path / "results")
    assert (tmp_path / "orders.csv").read_bytes() == before


def test_runs_as_module(project, tmp_path):
    """python -m failiso works as a real separate process."""
    result = subprocess.run(
        [sys.executable, "-m", "failiso", "run", str(shop(project)), "--out", str(tmp_path / "r")],
        cwd=REPO, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr


def test_header_only_csv_runs_as_module(tmp_path):
    """A table with no data rows exits cleanly and writes both CSV headers."""
    (tmp_path / "empty.csv").write_text("id\n", encoding="utf-8")
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"tables": {"empty": {"file": "empty.csv", "key": "id"}}}), encoding="utf-8")
    out = tmp_path / "results"
    result = subprocess.run(
        [sys.executable, "-m", "failiso", "run", str(cfg), "--out", str(out)],
        cwd=REPO, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert (out / "clean" / "empty.csv").read_text(encoding="utf-8").strip() == "id"
    assert (out / "quarantine" / "empty.csv").read_text(encoding="utf-8").strip() == "id,_status,_reason,_root"


def test_quiet_keeps_exit_codes_without_printing(project, tmp_path, capsys):
    """Quiet runs still return 0, 1 or 2, but print nothing to either stream."""
    cfg = shop(project)
    assert main(["run", str(cfg), "--out", str(tmp_path / "clean"), "--quiet"]) == 0
    assert capsys.readouterr() == ("", "")

    cfg = shop(project, order_customer="9")
    assert main(["run", str(cfg), "--out", str(tmp_path / "bad"), "--quiet"]) == 1
    assert capsys.readouterr() == ("", "")

    cfg = shop(project, link_to="people")
    assert main(["run", str(cfg), "--out", str(tmp_path / "invalid"), "--quiet"]) == 2
    assert capsys.readouterr() == ("", "")


def test_summary_json_reports_every_status(project, tmp_path):
    """The optional JSON summary counts clean, failed and isolated rows."""
    cfg = project({
        "customers": {"rows": [{"customer_id": "1"}], "key": "customer_id"},
        "orders": {"rows": [{"order_id": "10", "customer_id": "9"}], "key": "order_id",
                   "links": [{"column": "customer_id", "to": "customers"}]},
        "payments": {"rows": [{"payment_id": "100", "order_id": "10"}], "key": "payment_id",
                     "links": [{"column": "order_id", "to": "orders"}]},
    })
    out = tmp_path / "results"
    assert main(["run", str(cfg), "--out", str(out), "--summary-json"]) == 1
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary == {
        "customers": {"clean": 1, "failed": 0, "isolated": 0},
        "orders": {"clean": 0, "failed": 1, "isolated": 0},
        "payments": {"clean": 0, "failed": 0, "isolated": 1},
    }
