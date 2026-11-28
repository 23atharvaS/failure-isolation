import subprocess
import sys
from pathlib import Path

from failiso.__main__ import main

REPO = Path(__file__).resolve().parents[1]


def shop(project, order_customer="1", customer_columns=None, link_to="customers"):
    return project({
        "customers": {"rows": [{"customer_id": "1", "email": "a@x.com"}], "key": "customer_id",
                      "columns": customer_columns or {"email": {"required": True}}},
        "orders": {"rows": [{"order_id": "10", "customer_id": order_customer}], "key": "order_id",
                   "links": [{"column": "customer_id", "to": link_to}]},
    })


def run(cfg, out):
    return main(["run", str(cfg), "--out", str(out)])


def test_all_clean_exits_0(project, tmp_path, capsys):
    out = tmp_path / "results"
    assert run(shop(project), out) == 0
    assert (out / "clean" / "orders.csv").exists()
    printed = capsys.readouterr().out
    assert "customers" in printed and "orders" in printed


def test_failures_exit_1(project, tmp_path):
    out = tmp_path / "results"
    assert run(shop(project, order_customer="9"), out) == 1
    assert "- orders:10 (broken link customer_id -> customers) -> nothing else" in \
        (out / "report.md").read_text(encoding="utf-8")


def test_cycle_exits_2_and_writes_nothing(project, tmp_path, capsys):
    cfg = project({"a": {"rows": [{"id": "1"}], "key": "id", "links": [{"column": "id", "to": "a"}]}})
    out = tmp_path / "results"
    assert run(cfg, out) == 2
    assert not out.exists()
    assert "config error" in capsys.readouterr().err


def test_unknown_table_exits_2(project, tmp_path):
    out = tmp_path / "results"
    assert run(shop(project, link_to="people"), out) == 2
    assert not out.exists()


def test_missing_column_exits_2(project, tmp_path):
    out = tmp_path / "results"
    assert run(shop(project, customer_columns={"phone": {"required": True}}), out) == 2
    assert not out.exists()


def test_missing_csv_exits_2(project, tmp_path):
    cfg = shop(project)
    (tmp_path / "orders.csv").unlink()
    out = tmp_path / "results"
    assert run(cfg, out) == 2
    assert not out.exists()


def test_inputs_are_not_modified(project, tmp_path):
    cfg = shop(project, order_customer="9")
    before = (tmp_path / "orders.csv").read_bytes()
    run(cfg, tmp_path / "results")
    assert (tmp_path / "orders.csv").read_bytes() == before


def test_runs_as_module(project, tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "failiso", "run", str(shop(project)), "--out", str(tmp_path / "r")],
        cwd=REPO, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
