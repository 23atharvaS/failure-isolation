"""
report.py

Project: Failure Isolation in Linked Datasets
Course: AAI/CPE/EE 551
Authors: Atharva Sawant, Kevin Mudaliar, Drishti Parekh
Date: December 2026

Turns the row labels into outputs: clean/<table>.csv with the rows that are
safe to use, quarantine/<table>.csv with the bad rows and why they are bad,
report.md with per-table counts and how far each root failure spread, and
summary.png, a stacked bar chart of clean, failed and isolated rows per table.
"""
import json
from collections import Counter

import pandas as pd
# Figure instead of pyplot: it needs no screen or GUI backend, so the CLI and tests can draw too
from matplotlib.figure import Figure


def counts(results):
    """Count rows per status for each table: {table: Counter({"clean": n, "failed": n, "isolated": n})}."""
    return {name: Counter(r.status for r in rows) for name, rows in results.items()}


def write_outputs(order, frames, results, out_dir, summary_json=False):
    """Write clean and quarantine CSVs, report.md and summary.png into out_dir.

    order: table names, parents first.
    frames: {table name: DataFrame of its rows}.
    results: {table name: [RowResult per row]} from LinkedDataset.isolate().
    summary_json: also write per-table counts to summary.json when True.
    """
    for sub in ("clean", "quarantine"):
        (out_dir / sub).mkdir(parents=True, exist_ok=True)
    for name in order:
        df, rows = frames[name], results[name]
        # a boolean mask lets pandas split one table into its clean and bad rows
        is_clean = pd.Series([r.status == "clean" for r in rows], index=df.index, dtype=bool)
        df.loc[is_clean].to_csv(out_dir / "clean" / f"{name}.csv", index=False)
        bad = df.loc[~is_clean].copy()
        bad_rows = [r for r in rows if r.status != "clean"]
        bad["_status"] = [r.status for r in bad_rows]
        bad["_reason"] = ["; ".join(r.reasons) for r in bad_rows]
        bad["_root"] = ["; ".join(r.roots) for r in bad_rows]
        bad.to_csv(out_dir / "quarantine" / f"{name}.csv", index=False)
    (out_dir / "report.md").write_text(render_report(order, results), encoding="utf-8")
    plot_summary(order, results, out_dir / "summary.png")
    if summary_json:
        tally = counts(results)
        summary = {
            name: {status: tally[name][status] for status in ("clean", "failed", "isolated")}
            for name in order
        }
        (out_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


def plot_summary(order, results, path):
    """Draw a stacked bar per table (clean, failed, isolated rows), save it to path and return the Figure."""
    tally = counts(results)
    figure = Figure(figsize=(7, 4))
    axes = figure.subplots()
    bottom = [0] * len(order)
    for status, colour in (("clean", "#4c9a6a"), ("failed", "#c8463d"), ("isolated", "#e8a33d")):
        heights = [tally[name][status] for name in order]
        axes.bar(order, heights, bottom=bottom, color=colour, label=status)
        # the next status is stacked on top of the bars drawn so far
        bottom = [b + h for b, h in zip(bottom, heights)]
    axes.set_ylabel("rows")
    axes.set_title("Rows per table")
    axes.legend()
    figure.tight_layout()
    figure.savefig(path, dpi=120)
    return figure


def render_report(order, results):
    """Return report.md as text: a counts table and every root failure with how far it spread."""
    tally = counts(results)
    lines = ["# Failure isolation report", "",
             "| Table | Clean | Failed | Isolated |", "|---|---|---|---|"]
    for name in order:
        c = tally[name]
        lines.append(f"| {name} | {c['clean']} | {c['failed']} | {c['isolated']} |")

    spread = {}  # root -> Counter of isolated rows per table
    for name in order:
        for r in results[name]:
            if r.status == "isolated":
                for root in r.roots:
                    spread.setdefault(root, Counter())[name] += 1
    # dict.fromkeys keeps each root once, in the order it was found
    roots = dict.fromkeys(r.roots[0] for name in order for r in results[name] if r.status == "failed")

    lines += ["", "## Root failures", ""]
    if not roots:
        lines.append("None. Every row is clean.")
    for root in roots:
        hit = spread.get(root)
        reach = ", ".join(f"{n} {table}" for table, n in hit.items()) if hit else "nothing else"
        lines.append(f"- {root} -> {reach}")
    return "\n".join(lines) + "\n"
