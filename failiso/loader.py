"""Read each table's CSV with every cell as text."""
import pandas as pd

from .config import ConfigError


def load_tables(tables):
    frames = {}
    for name, t in tables.items():
        if not t.path.is_file():
            raise ConfigError(f"table '{name}': file not found: {t.path}")
        try:
            df = pd.read_csv(t.path, dtype=str, keep_default_na=False).fillna("")
        except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as e:
            raise ConfigError(f"table '{name}': cannot read {t.path}: {e}")
        needed = [t.key] + [link.column for link in t.links] + list(t.columns)
        missing = [c for c in dict.fromkeys(needed) if c not in df.columns]
        if missing:
            raise ConfigError(f"table '{name}': column(s) not in CSV: {missing}")
        frames[name] = df
    return frames
