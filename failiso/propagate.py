"""Label every row clean, failed or isolated, parents before children."""
from dataclasses import dataclass, field

from .checks import row_failures
from .config import table_order


@dataclass
class RowResult:
    status: str  # "clean", "failed" or "isolated"
    reasons: list = field(default_factory=list)
    roots: list = field(default_factory=list)


def isolate(tables, frames):
    results = {}
    for name in table_order(tables):
        table, df = tables[name], frames[name]
        own = row_failures(table, df)
        indexes = [_key_index(tables[link.to], frames[link.to]) for link in table.links]
        rows = []
        for i, record in enumerate(df.to_dict("records")):
            reasons, roots = list(own[i]), []
            for link, index in zip(table.links, indexes):
                value = record[link.column].strip()
                if not value:
                    continue
                matches = index.get(value)
                if matches is None:
                    reasons.append(f"broken link {link.column} -> {link.to}")
                    continue
                for j in matches:
                    roots += results[link.to][j].roots
            if reasons:
                key = record[table.key].strip() or f"row {i + 2}"
                rows.append(RowResult("failed", reasons, [f"{name}:{key} ({', '.join(reasons)})"]))
            elif roots:
                rows.append(RowResult("isolated", ["depends on failed record"], list(dict.fromkeys(roots))))
            else:
                rows.append(RowResult("clean"))
        results[name] = rows
    return results


def _key_index(table, df):
    """key value -> row indexes (more than one when the key is duplicated)."""
    index = {}
    for i, key in enumerate(df[table.key]):
        index.setdefault(key.strip(), []).append(i)
    return index
