"""python -m failiso run config.json --out results/"""
import argparse
import sys
from pathlib import Path

from .config import ConfigError, load_config, table_order
from .loader import load_tables
from .propagate import isolate
from .report import counts, write_outputs


def main(argv=None):
    parser = argparse.ArgumentParser(prog="failiso", description="Quarantine bad records in linked CSV files.")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="check the tables described by a config file")
    run.add_argument("config", type=Path, help="path to the JSON config")
    run.add_argument("--out", type=Path, default=Path("results"), help="output folder (default: results)")
    args = parser.parse_args(argv)

    try:
        tables = load_config(args.config)
        frames = load_tables(tables)
    except ConfigError as e:
        print(f"config error: {e}", file=sys.stderr)
        return 2

    order = table_order(tables)
    results = isolate(tables, frames)
    write_outputs(order, frames, results, args.out)

    tally = counts(results)
    for name in order:
        c = tally[name]
        print(f"{name:<15} clean {c['clean']:>6}   failed {c['failed']:>6}   isolated {c['isolated']:>6}")
    print(f"results written to {args.out}")
    return 0 if all(c["failed"] + c["isolated"] == 0 for c in tally.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
