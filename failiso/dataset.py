"""
dataset.py

Project: Failure Isolation in Linked Datasets
Course: AAI/CPE/EE 551
Authors: Atharva Sawant, Kevin Mudaliar, Drishti Parekh
Date: December 2026

Defines LinkedDataset, the whole set of linked tables, and RowResult, the
label given to each row. LinkedDataset is built from a config file, loads
every table, and isolates failures: each row is labelled clean, failed (it
broke a check itself) or isolated (it depends on a failed row), with parent
tables handled before their children so failures flow down the links.
"""
from dataclasses import dataclass, field

from .config import load_config, table_order


@dataclass
class RowResult:
    """The label of one row: its status, why it got it, and which root failures caused it."""

    status: str  # "clean", "failed" or "isolated"
    reasons: list = field(default_factory=list)
    roots: list = field(default_factory=list)

    def __str__(self):
        """Readable label, e.g. "isolated: depends on failed record (root: customers:5 (email missing))"."""
        if self.status == "clean":
            return "clean"
        return f"{self.status}: {'; '.join(self.reasons)} (root: {'; '.join(self.roots)})"


class LinkedDataset:
    """A group of LinkedTable objects joined by links (composition: the dataset owns its tables)."""

    def __init__(self, tables):
        """tables: dict of table name -> LinkedTable."""
        self.tables = tables

    @classmethod
    def from_config(cls, config_path):
        """Build a dataset from a JSON config file. Raises ConfigError if the config is invalid."""
        return cls(load_config(config_path))

    def load(self):
        """Load every table's CSV and return the dataset itself so calls can be chained."""
        for table in self.tables.values():
            table.load()
        return self

    def order(self):
        """Table names with every parent before its children."""
        return table_order(self.tables)

    def isolate(self):
        """Label every row of every table. Returns {table name: [RowResult, one per row]}."""
        results = {}
        # parents first, so a parent's results are ready when its children look them up
        for name in self.order():
            table = self.tables[name]
            own = table.own_failures()
            indexes = [self.tables[link.to].key_index() for link in table.links]
            rows = []
            for i, record in enumerate(table.frame.to_dict("records")):
                reasons, roots = list(own[i]), []
                for link, index in zip(table.links, indexes):
                    value = record[link.column].strip()
                    if not value:
                        # an empty link is only a failure when the column is required, which own checks cover
                        continue
                    matches = index.get(value)
                    if matches is None:
                        reasons.append(f"broken link {link.column} -> {link.to}")
                        continue
                    for j in matches:
                        roots += results[link.to][j].roots
                if reasons:
                    # a row with its own failure is a root itself, even if a parent is bad too
                    key = record[table.key].strip() or f"row {i + 2}"  # +2: header line and 1-based lines
                    rows.append(RowResult("failed", reasons, [f"{name}:{key} ({', '.join(reasons)})"]))
                elif roots:
                    rows.append(RowResult("isolated", ["depends on failed record"], list(dict.fromkeys(roots))))
                else:
                    rows.append(RowResult("clean"))
            results[name] = rows
        return results

    def __getitem__(self, name):
        """The LinkedTable with this name, e.g. dataset["orders"]."""
        return self.tables[name]

    def __len__(self):
        """Total number of loaded rows across all tables."""
        return sum(len(table) for table in self.tables.values())

    def __str__(self):
        """One line per table, parents first."""
        return "\n".join(str(self.tables[name]) for name in self.order())
