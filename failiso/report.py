"""Write clean and quarantined CSVs plus report.md."""
from collections import Counter

import pandas as pd
from matplotlib.figure import Figure


def counts(results):
    return {name: Counter(r.status for r in rows) for name, rows in results.items()}


def write_outputs(order, frames, results, out_dir):
    for sub in ("clean", "quarantine"):
        (out_dir / sub).mkdir(parents=True, exist_ok=True)
    for name in order:
        df, rows = frames[name], results[name]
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


def plot_summary(order, results, path):
    tally = counts(results)
    figure = Figure(figsize=(7, 4))
    axes = figure.subplots()
    bottom = [0] * len(order)
    for status, colour in (("clean", "#4c9a6a"), ("failed", "#c8463d"), ("isolated", "#e8a33d")):
        heights = [tally[name][status] for name in order]
        axes.bar(order, heights, bottom=bottom, color=colour, label=status)
        bottom = [b + h for b, h in zip(bottom, heights)]
    axes.set_ylabel("rows")
    axes.set_title("Rows per table")
    axes.legend()
    figure.tight_layout()
    figure.savefig(path, dpi=120)
    return figure


def render_report(order, results):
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
    roots = dict.fromkeys(r.roots[0] for name in order for r in results[name] if r.status == "failed")

    lines += ["", "## Root failures", ""]
    if not roots:
        lines.append("None. Every row is clean.")
    for root in roots:
        hit = spread.get(root)
        reach = ", ".join(f"{n} {table}" for table, n in hit.items()) if hit else "nothing else"
        lines.append(f"- {root} -> {reach}")
    return "\n".join(lines) + "\n"
