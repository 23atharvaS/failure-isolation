import pandas as pd

from failiso.dataset import RowResult
from failiso.report import counts, plot_summary, render_report, write_outputs

ROOT = "customers:1 (email missing)"


def sample():
    frames = {
        "customers": pd.DataFrame([{"customer_id": "1", "email": ""},
                                   {"customer_id": "2", "email": "b@x.com"}], dtype=str),
        "orders": pd.DataFrame([{"order_id": "10", "customer_id": "1"},
                                {"order_id": "11", "customer_id": "2"}], dtype=str),
    }
    results = {
        "customers": [RowResult("failed", ["email missing"], [ROOT]), RowResult("clean")],
        "orders": [RowResult("isolated", ["depends on failed record"], [ROOT]), RowResult("clean")],
    }
    return ["customers", "orders"], frames, results


def read(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False).to_dict("records")


def test_counts():
    _, _, results = sample()
    assert counts(results)["orders"] == {"isolated": 1, "clean": 1}
    assert counts(results)["orders"]["failed"] == 0


def test_write_outputs_splits_rows(tmp_path):
    order, frames, results = sample()
    write_outputs(order, frames, results, tmp_path)
    assert read(tmp_path / "clean" / "orders.csv") == [{"order_id": "11", "customer_id": "2"}]
    assert read(tmp_path / "quarantine" / "orders.csv") == [{
        "order_id": "10", "customer_id": "1", "_status": "isolated",
        "_reason": "depends on failed record", "_root": ROOT,
    }]
    assert read(tmp_path / "quarantine" / "customers.csv")[0]["_status"] == "failed"
    assert (tmp_path / "report.md").read_text(encoding="utf-8") == render_report(order, results)


def test_report_shows_counts_and_spread():
    order, _, results = sample()
    text = render_report(order, results)
    assert "| customers | 1 | 1 | 0 |" in text
    assert "| orders | 1 | 0 | 1 |" in text
    assert f"- {ROOT} -> 1 orders" in text


def test_root_that_spread_nowhere():
    results = {"a": [RowResult("failed", ["x missing"], ["a:1 (x missing)"])]}
    assert "- a:1 (x missing) -> nothing else" in render_report(["a"], results)


def test_report_when_everything_is_clean():
    assert "None. Every row is clean." in render_report(["a"], {"a": [RowResult("clean")]})


def test_empty_table_writes_headers_only(tmp_path):
    frames = {"a": pd.DataFrame(columns=["id"], dtype=str)}
    write_outputs(["a"], frames, {"a": []}, tmp_path)
    assert (tmp_path / "clean" / "a.csv").read_text().strip() == "id"
    assert (tmp_path / "quarantine" / "a.csv").read_text().strip() == "id,_status,_reason,_root"


def test_write_outputs_saves_summary_chart(tmp_path):
    order, frames, results = sample()
    write_outputs(order, frames, results, tmp_path)
    assert (tmp_path / "summary.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_plot_summary_stacks_counts_per_table(tmp_path):
    order, _, results = sample()
    figure = plot_summary(order, results, tmp_path / "chart.png")
    bars = figure.axes[0].patches
    # 2 tables x 3 statuses, drawn clean, failed, isolated
    assert [bar.get_height() for bar in bars] == [1, 1, 1, 0, 0, 1]
    assert (tmp_path / "chart.png").exists()
