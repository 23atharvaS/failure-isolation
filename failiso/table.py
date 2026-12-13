"""
table.py

Project: Failure Isolation in Linked Datasets
Course: AAI/CPE/EE 551
Authors: Atharva Sawant, Kevin Mudaliar, Drishti Parekh
Date: December 2026

Defines LinkedTable, one CSV table from the config. A LinkedTable knows its
file, its key column, the links to its parent tables and the rules for its
columns. It loads the CSV with pandas, runs the per-row checks on itself and
builds an index of its keys so child tables can look up their parents.
"""
from pathlib import Path

import pandas as pd

from .checks import row_failures
from .config import ConfigError


class LinkedTable:
    """One table of the dataset: its config plus the rows loaded from its CSV."""

    def __init__(self, name, path, key, links=None, columns=None):
        """Store the table's config. The rows stay empty (frame is None) until load() runs.

        name: table name used in the config and in root messages, e.g. "orders".
        path: path of the CSV file.
        key: column that identifies a row, e.g. "order_id".
        links: list of Link objects that point to parent tables.
        columns: dict of column name -> rule dict, e.g. {"amount": {"type": "float"}}.
        """
        self.name = name
        self.path = Path(path)
        self.key = key
        # None instead of [] / {} as defaults so two tables never share one list
        self.links = links if links is not None else []
        self.columns = columns if columns is not None else {}
        self.frame = None

    def load(self):
        """Read the CSV into self.frame and return it.

        Raises ConfigError if the file is missing or unreadable, or if the key,
        a link column or a rule column is not in the CSV.
        """
        if not self.path.is_file():
            raise ConfigError(f"table '{self.name}': file not found: {self.path}")
        try:
            # every cell is read as text so "007" stays "007"; the checks parse types themselves
            frame = pd.read_csv(self.path, dtype=str, keep_default_na=False).fillna("")
        except UnicodeDecodeError as e:
            # Do not guess an encoding, since that could silently change names or other values.
            raise ConfigError(f"table '{self.name}': {self.path} is not UTF-8") from e
        except (pd.errors.ParserError, pd.errors.EmptyDataError) as e:
            raise ConfigError(f"table '{self.name}': cannot read {self.path}: {e}") from e
        needed = [self.key] + [link.column for link in self.links] + list(self.columns)
        # dict.fromkeys removes repeats but keeps the order for a readable message
        missing = [column for column in dict.fromkeys(needed) if column not in frame.columns]
        if missing:
            raise ConfigError(f"table '{self.name}': column(s) not in CSV: {missing}")
        self.frame = frame
        return frame

    def own_failures(self):
        """List of failure reasons per row, from the row's own values only (links not included)."""
        return row_failures(self, self.frame)

    def key_index(self):
        """Map each key value to its row indexes (more than one when the key is duplicated)."""
        index = {}
        for i, key in enumerate(self.frame[self.key]):
            index.setdefault(key.strip(), []).append(i)
        return index

    def __len__(self):
        """Number of loaded rows (0 before load)."""
        return 0 if self.frame is None else len(self.frame)

    def __str__(self):
        """One line summary, e.g. "orders: 150 rows, key order_id, links customer_id -> customers"."""
        rows = "not loaded" if self.frame is None else f"{len(self)} rows"
        links = ", ".join(str(link) for link in self.links) or "none"
        return f"{self.name}: {rows}, key {self.key}, links {links}"
