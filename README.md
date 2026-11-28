# Failure Isolation in Linked Datasets

Checks CSV files that are linked by keys (for example customers -> orders -> payments).
Every bad record is quarantined together with everything that depends on it, and each
quarantined row says which record caused it. Clean rows are written out so they can still be used.

## Setup

```
pip install -r requirements.txt
```

## Run

```
python -m failiso run sample/config.json --out results
```

Exit code: `0` all clean, `1` failures found, `2` config or file error (nothing written).

Outputs in `results/`:
- `clean/<table>.csv`: rows safe to use
- `quarantine/<table>.csv`: bad rows with `_status` (`failed` = the cause, `isolated` = depends on a failed row), `_reason` and `_root`
- `report.md`: counts per table and how far each root failure spread

## Config

Each table needs a `file` and a `key`. `links` connect a column to a parent table's key.
`columns` set rules: `type` (int, float, str, date), `required`, `min`, `max`, `unique`,
`allowed`, `regex`. Duplicate keys are always checked. See `sample/config.json`.

## Tests

```
python -m pytest
```

`sample/make_sample.py` rebuilds the demo data with known bad rows; the tests check the tool
quarantines exactly those rows and the rows that depend on them.
