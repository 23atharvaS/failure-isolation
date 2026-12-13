"""
__main__.py

Project: Failure Isolation in Linked Datasets
Course: AAI/CPE/EE 551
Authors: Atharva Sawant, Kevin Mudaliar, Drishti Parekh
Date: December 2026

Command line entry point, a second way to run the tool besides main.ipynb:

    python -m failiso run sample/config.json --out results

It loads the dataset from the config, isolates failures, writes the outputs
and prints a per-table summary. Exit code 0 means every row is clean, 1 means
failures were found and 2 means the config or a CSV file is wrong (nothing is
written in that case).
"""
import argparse
import sys
from pathlib import Path

from .config import ConfigError
from .dataset import LinkedDataset
from .report import counts, write_outputs


def main(argv=None):
    """Parse the arguments, run the isolation and return the exit code (0, 1 or 2).

    argv: list of arguments; None means the real command line (tests pass a list).
    """
    parser = argparse.ArgumentParser(prog="failiso", description="Quarantine bad records in linked CSV files.")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="check the tables described by a config file")
    run.add_argument("config", type=Path, help="path to the JSON config")
    run.add_argument("--out", type=Path, default=Path("results"), help="output folder (default: results)")
    run.add_argument("--quiet", action="store_true", help="suppress command output")
    run.add_argument("--summary-json", action="store_true", help="write per-table counts to summary.json")
    args = parser.parse_args(argv)

    try:
        dataset = LinkedDataset.from_config(args.config).load()
    except ConfigError as e:
        # stop before writing anything so a bad run never leaves half an output folder
        if not args.quiet:
            print(f"config error: {e}", file=sys.stderr)
        return 2

    order = dataset.order()
    results = dataset.isolate()
    write_outputs(order, {name: dataset[name].frame for name in order}, results, args.out,
                  summary_json=args.summary_json)

    tally = counts(results)
    if not args.quiet:
        for name in order:
            c = tally[name]
            print(f"{name:<15} clean {c['clean']:>6}   failed {c['failed']:>6}   isolated {c['isolated']:>6}")
        print(f"results written to {args.out}")
    return 0 if all(c["failed"] + c["isolated"] == 0 for c in tally.values()) else 1


# only runs when started with python -m failiso, not when a test imports main()
if __name__ == "__main__":
    sys.exit(main())
