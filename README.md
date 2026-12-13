# Failure Isolation in Linked Datasets

AAI/CPE/EE 551 Course Project, Stevens Institute of Technology, December 2026.

## Project description

### Overview

Real data is usually split across tables that point at each other by keys. A small online store, for
example, keeps **customers**, **orders** (each order points to a customer by `customer_id`) and
**payments** (each payment points to an order by `order_id`). One bad record, such as a customer with
a broken email, a duplicated customer ID or an order pointing to a customer that does not exist,
silently corrupts everything built on top of it: revenue per customer, payment reconciliation,
dashboards and reports. Deleting the bad row is not enough, because the rows that depend on it are
now wrong too, and nobody can tell which record caused the problem.

This program checks linked CSV tables and labels every row:

| Label | Meaning |
|---|---|
| `clean` | the row passed its own checks and every parent row it links to is clean |
| `failed` | the row broke a check itself; it is a **root failure** |
| `isolated` | the row is fine on its own but depends on a failed (or isolated) row |

Clean rows are written out so they can still be used. Failed and isolated rows are quarantined with
the reason and the root record that caused them, and a report shows how far each root failure spread
(for example `customers:5 (email missing) -> 1 orders, 6 payments`).

**Who would use it:** data engineers and data analysts who load linked data (store, bank, hospital,
inventory exports) and need to know which rows are safe to use and why the others are not.

### Functionalities

- Reads a JSON config that describes the tables: CSV file, key column, links to parent tables and rules per column.
- Validates the config first (unknown rules, links to unknown tables, links that form a cycle, missing files or columns) and stops with a clear message.
- Checks every row: required values, types (`int`, `float`, `str`, `date`), `min`/`max`, `allowed` values, `regex`, `unique` values and duplicate keys.
- Follows the links parent first and passes failures down: a broken link (a key that matches no parent) is a failure; a row whose parent is bad is isolated with the parent as its root.
- Writes clean CSVs, quarantine CSVs with `_status`, `_reason`, `_root`, a `report.md` and a stacked bar chart `summary.png`.
- Runs from the Jupyter notebook `main.ipynb` (the main program) or from the command line.

## Data source

The sample data in `sample/` (`customers.csv` 50 rows, `orders.csv` 150 rows, `payments.csv` 200 rows)
is **synthetic data created by our own script** `sample/make_sample.py`. The script uses Python's
`random` module with a fixed seed (7), so it writes the same files every time. It contains no real
people or companies, so there are no IP or privacy issues. The script plants known bad rows on purpose
(at least one of every failure type) and writes `sample/expected.json`, the exact list of rows that
should fail and be isolated, which the tests use to check the program's answer.

To rebuild the sample data: `python sample/make_sample.py`

**Using your own CSV files:** write a config like `sample/config.json` (see [Config format](#config-format))
that names your CSV files (paths are relative to the config file), then either change `CONFIG` in the
first code cell of `main.ipynb` to your config path, or run
`python -m failiso run path/to/your_config.json --out results`.

For this project, we used the Brazilian E-Commerce Public Dataset by Olist (https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), which is available under the CC BY-NC-SA 4.0 license. The data/olist/ folder contains a small subset of the original dataset, with approximately 300 rows per table, created using the data/olist/make_subset.py script. To run the failure isolation tool on this dataset, use the command python -m failiso run data/olist/config.json --out results/olist.

## Project file/module structure

```
failure-isolation/
├── main.ipynb               main program: loads the sample, isolates failures, shows tables, report and chart
├── failiso/                 the package that main.ipynb imports
│   ├── __init__.py          marks the folder as a package
│   ├── __main__.py          command line: python -m failiso run <config> --out <folder>
│   ├── config.py            load_config, table_order, ConfigError, Link (reads and validates the JSON config)
│   ├── checks.py            row_failures and helpers (per-row checks: types, required, min/max, allowed, regex, unique, duplicate key)
│   ├── table.py             class LinkedTable (one CSV table: load, own_failures, key_index, __len__, __str__)
│   ├── dataset.py           class LinkedDataset (all tables, isolate, __getitem__, __len__, __str__) and RowResult
│   └── report.py            counts, render_report, write_outputs, plot_summary (outputs and matplotlib chart)
├── data/olist/              small subset of the real Olist dataset, its config.json and make_subset.py
├── sample/
│   ├── make_sample.py       our script that generates the synthetic sample data
│   ├── config.json          describes the three sample tables and their rules
│   ├── customers.csv        sample input
│   ├── orders.csv           sample input
│   ├── payments.csv         sample input
│   └── expected.json        rows that should fail / be isolated (used by the tests)
├── tests/                   pytest tests (75 tests)
│   ├── conftest.py          fixture that writes tiny CSVs and a config for a test
│   ├── test_checks.py       per-row checks
│   ├── test_config.py       config loading, validation, Link == and str
│   ├── test_table.py        LinkedTable loading, errors, len, str, key_index
│   ├── test_dataset.py      failure propagation, LinkedDataset len/str/[], RowResult str
│   ├── test_report.py       outputs, report text and chart
│   ├── test_cli.py          command line exit codes
│   ├── test_sample.py       end-to-end run on the sample data against expected.json
│   └── test_olist.py        end-to-end run on the real Olist subset
├── requirements.txt         Python libraries to install
├── pytest.ini               pytest settings (test folder, import path)
└── README.md                this file
```

The program writes its outputs to `results/` (created when it runs, not stored in git).

## Dependencies and environment

- **Python:** 3.14 (tested with 3.14.7). Python 3.12 and 3.13 also work.
- **Libraries** (in `requirements.txt`, installed in the steps below):
  - `pandas` (>= 2.3.3): reads the CSV files and splits rows into clean and quarantine files
  - `matplotlib` (>= 3.10.6): draws the summary bar chart
  - `pytest` (>= 8.4): runs the tests
  - `notebook` (>= 7.4) and `ipykernel` (>= 6.30): Jupyter, to open and run `main.ipynb`
  - Everything else is from the Python standard library: `json`, `re`, `math`, `datetime`, `graphlib`, `collections`, `argparse`, `pathlib`, `tempfile`, `csv`, `random`.
- **Jupyter kernel:** `Python (failiso)` (kernel name `failiso`). It is the Python inside the project's
  `.venv` folder and is registered by the install steps below. `main.ipynb` is saved with this kernel
  selected.

## Step-by-step: install and run on Windows

You need Python 3.14 and Git. If you already have them, start at step 3.

1. Install Python 3.14 from https://www.python.org/downloads/windows/ (Windows installer, 64-bit).
   In the first installer screen tick **"Add python.exe to PATH"**, then click **Install Now**.
   (If you use Python 3.12 or 3.13 instead, replace `3.14` with your version in step 4.)
2. Install Git from https://git-scm.com/download/win (the default options are fine).
3. Open **Command Prompt**: press the Windows key, type `cmd`, press Enter.
4. Run these commands one at a time:

   ```
   git clone https://github.com/23atharvaS/failure-isolation.git failure-isolation
   cd failure-isolation
   py -3.14 -m venv .venv
   .venv\Scripts\activate.bat
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   python -m ipykernel install --sys-prefix --name failiso --display-name "Python (failiso)"
   ```

   After `activate.bat` the prompt starts with `(.venv)`. Every command below must be run in a prompt
   that shows `(.venv)`. If you open a new Command Prompt later, run `cd failure-isolation` and
   `.venv\Scripts\activate.bat` again.

5. Run the main program in Jupyter:

   ```
   jupyter notebook main.ipynb
   ```

   Your browser opens `main.ipynb`. Check that the top right corner shows the kernel
   **Python (failiso)**; if it does not, click **Kernel > Change Kernel...** and choose
   **Python (failiso)**. Then click **Run > Run All Cells**. All cells finish in a few seconds; the
   last cells show the report, the chart and the three error-handling examples. To stop Jupyter, close
   the browser tab and press `Ctrl+C` twice in the Command Prompt.

   *Alternative: VS Code.* Install VS Code and its **Python** and **Jupyter** extensions. Click
   **File > Open Folder...** and open the `failure-isolation` folder. Open `main.ipynb`, click
   **Select Kernel** (top right) > **Python Environments...** > **.venv (Python 3.14)**, then click
   **Run All**.

   *Alternative: no browser.* `jupyter nbconvert --to notebook --execute --inplace main.ipynb` runs
   every cell and saves the outputs into `main.ipynb`.

6. Look at the outputs in the `results` folder (`dir results /s` lists them):
   `results\clean\<table>.csv`, `results\quarantine\<table>.csv`, `results\report.md`, `results\summary.png`.
7. Run the tests:

   ```
   python -m pytest
   ```

   The last line should say `75 passed`.
8. Optional, the command line version of the same run:

   ```
   python -m failiso run sample\config.json --out results
   ```

   It prints a summary per table. Exit code `1` means failures were found (expected for the sample),
   `0` means every row is clean and `2` means the config or a CSV file is wrong (nothing is written).

## Step-by-step: install and run on Mac

You need Python 3.14 and Git. If you already have them, start at step 3.

1. Install Python 3.14 from https://www.python.org/downloads/macos/ (macOS installer) and run the
   installer with the default options. (If you use Python 3.12 or 3.13 instead, replace `3.14` with
   your version in step 4.)
2. Install Git: open Terminal and run `git --version`. If Git is missing, macOS offers to install the
   Command Line Developer Tools; click **Install**.
3. Open **Terminal** (Applications > Utilities > Terminal).
4. Run these commands one at a time:

   ```
   git clone https://github.com/23atharvaS/failure-isolation.git failure-isolation
   cd failure-isolation
   python3.14 -m venv .venv
   source .venv/bin/activate
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   python -m ipykernel install --sys-prefix --name failiso --display-name "Python (failiso)"
   ```

   After `source .venv/bin/activate` the prompt starts with `(.venv)`. Every command below must be
   run in a Terminal that shows `(.venv)`. If you open a new Terminal later, run `cd failure-isolation`
   and `source .venv/bin/activate` again.

5. Run the main program in Jupyter:

   ```
   jupyter notebook main.ipynb
   ```

   Your browser opens `main.ipynb`. Check that the top right corner shows the kernel
   **Python (failiso)**; if it does not, click **Kernel > Change Kernel...** and choose
   **Python (failiso)**. Then click **Run > Run All Cells**. To stop Jupyter, close the browser tab and
   press `Ctrl+C` twice in Terminal.

   *Alternative: VS Code.* Install VS Code and its **Python** and **Jupyter** extensions. Click
   **File > Open Folder...** and open the `failure-isolation` folder. Open `main.ipynb`, click
   **Select Kernel** (top right) > **Python Environments...** > **.venv (Python 3.14)**, then click
   **Run All**.

   *Alternative: no browser.* `jupyter nbconvert --to notebook --execute --inplace main.ipynb`.

6. Look at the outputs in the `results` folder (`ls -R results` lists them):
   `results/clean/<table>.csv`, `results/quarantine/<table>.csv`, `results/report.md`, `results/summary.png`.
7. Run the tests:

   ```
   python -m pytest
   ```

   The last line should say `75 passed`.
8. Optional, the command line version:

   ```
   python -m failiso run sample/config.json --out results
   ```

## Command-line options

For a command-line run that writes the same files and returns the same exit code without printing,
add `--quiet` after the config path.
Add `--summary-json` to also write `results/summary.json` with clean, failed and isolated counts
for each table. Both options can be used together.

## Config format

Each table needs a `file` (CSV path, relative to the config file) and a `key` (the column that
identifies a row). `links` connect a column to a parent table's key. `columns` set rules per column:
`type` (`int`, `float`, `str`, `date` as `YYYY-MM-DD`), `required`, `min`, `max`, `unique`, `allowed`
and `regex` (must match the whole value). Empty values skip every rule except `required`; keys are
always required and duplicate keys always fail. See `sample/config.json`:

```json
"orders": {
  "file": "orders.csv",
  "key": "order_id",
  "links": [{"column": "customer_id", "to": "customers"}],
  "columns": {
    "amount": {"type": "float", "required": true, "min": 0},
    "status": {"allowed": ["paid", "pending", "refunded"]}
  }
}
```

## How the project requirements are met

### Part 1 (all 10)

| # | Requirement | Where it is met |
|---|---|---|
| 1 | Two meaningful classes with constructors, attributes, methods, instance objects, and a relationship | `LinkedTable` (`failiso/table.py`): `__init__(name, path, key, links, columns)`, attributes `name`, `path`, `key`, `links`, `columns`, `frame`, methods `load()`, `own_failures()`, `key_index()`. `LinkedDataset` (`failiso/dataset.py`): `__init__(tables)`, `from_config()`, `load()`, `order()`, `isolate()`. **Composition:** a `LinkedDataset` holds a dict of `LinkedTable` objects (and each `LinkedTable` holds `Link` objects). Instances are created in `main.ipynb` (`dataset = LinkedDataset.from_config(CONFIG).load()`). |
| 2 | Two meaningful functions that solve the problem | `checks.row_failures()` (per-row checks), `config.load_config()` (read and validate the config), `config.table_order()` (parents-first order), `report.render_report()`, `report.write_outputs()`, `report.plot_summary()` |
| 3 | Two advanced libraries doing real work | **pandas**: `LinkedTable.load()` reads each CSV with `pd.read_csv`; `report.write_outputs()` splits rows with a boolean mask and writes CSVs; `main.ipynb` shows tables and the counts DataFrame. **matplotlib**: `report.plot_summary()` draws the stacked bar chart saved as `results/summary.png` and shown in `main.ipynb`. |
| 4 | Two exception-handling scenarios and two pytest tests | `ConfigError` is raised for invalid JSON / unreadable config (`config.load_config`, catches `OSError`, `json.JSONDecodeError`), for a link cycle (`config.table_order`, catches `graphlib.CycleError`), and for a missing or unreadable CSV or missing columns (`LinkedTable.load`, catches `pd.errors.ParserError`, `EmptyDataError`, `UnicodeDecodeError`). `checks._column_failures` catches `ValueError` from `checks._parse` to report a wrong type instead of crashing. `__main__.main` catches `ConfigError` and exits with code 2. The three "Error handling" sections at the end of `main.ipynb` show this: a config that links to an unknown table and a config that points to a missing CSV file (both raise `ConfigError`, which the notebook catches with `try/except` and prints), and bad values inside a CSV, which are quarantined instead of crashing the program.  **75 pytest tests** in `tests/`. |
| 5 | Meaningful data I/O | Reads `sample/config.json` (`config.load_config`) and the CSV files (`LinkedTable.load`); writes clean/quarantine CSVs, `report.md` and `summary.png` (`report.write_outputs`, `report.plot_summary`); `sample/make_sample.py` writes the sample CSVs and `expected.json`. |
| 6 | Two loops and two if statements | `for` loops: `LinkedDataset.isolate()` (tables, rows, links), `checks._column_failures()`, `LinkedTable.key_index()`, `report.write_outputs()`. `if` statements: `LinkedDataset.isolate()` (`if not value`, `if matches is None`, `if reasons / elif roots / else`), `checks._column_failures()`, `checks._parse()`, `LinkedTable.load()`. |
| 7 | Two mutable and two immutable types | Mutable: `list` (`RowResult.reasons`, `RowResult.roots`, `LinkedTable.links`), `dict` (`LinkedDataset.tables`, `LinkedTable.key_index()`), `set` (`config.TYPES`, `config.RULES`). Immutable: `str` (keys, reasons, root messages), `int` (counts, row indexes), `tuple` (`(status, colour)` pairs in `report.plot_summary`, `(self.column, self.to)` in `Link.__eq__`). |
| 8 | `__str__()` and another operator overload | `__str__`: `LinkedTable`, `LinkedDataset`, `RowResult` (`dataset.py`), `Link` (`config.py`). Others: `__len__` (`LinkedTable`, `LinkedDataset`), `__getitem__` (`LinkedDataset`), `__eq__` (`Link`). Tested in `tests/test_table.py`, `tests/test_dataset.py`, `tests/test_config.py`. |
| 9 | Docstrings, header information and comments | Every module (including tests and `sample/make_sample.py`) starts with a docstring holding the file name, project title, course, authors, date and purpose. Every class and function (including private helpers and tests) has a docstring right below its definition. Comments explain why, e.g. why cells are read as text, why `bool` is rejected as a number. |
| 10 | `__name__` | `if __name__ == "__main__":` in `failiso/__main__.py` and `sample/make_sample.py`, so the files run as scripts but can be imported by the tests without side effects. |

### Part 2 (5 components)

| # | Component | Where it is used |
|---|---|---|
| 1 | Comprehension | List comprehensions in `checks._repeated()` and `checks.row_failures()`; dict comprehension in `config.table_order()` (`graph = {name: {...} ...}`); set comprehension in `checks._column_failures()` (`{str(a) for a in rules["allowed"]}`); dict comprehension `frames = {...}` in `main.ipynb`. |
| 2 | Built-in modules | `json` and `re` (`config.py`), `graphlib.TopologicalSorter` (`config.table_order`), `collections.Counter` (`checks.py`, `report.py`), `datetime` and `math` (`checks._parse`), `argparse` (`__main__.py`), `pathlib`, `tempfile` (`main.ipynb`), `csv` and `random` (`sample/make_sample.py`). |
| 3 | Generator expression | `LinkedDataset.__len__()` (`sum(len(table) for table in ...)`), `report.counts()` (`Counter(r.status for r in rows)`), `checks._repeated()`, `LinkedDataset.__str__()`. |
| 4 | Special function `zip` | `LinkedDataset.isolate()` (`zip(table.links, indexes)`), `checks._add()`, `report.plot_summary()`, last cell of `main.ipynb`. |
| 5 | Set operations | Set difference `set(rules) - RULES` finds unknown rules in `config._check_rules()`; set union `set(...) \| set(...)` in `sample/make_sample.py` builds the bad order IDs. |

## How the grading rubric is met

| Rubric item | How |
|---|---|
| Program correctness (20) | `tests/test_sample.py` runs the whole program on the sample data and checks it quarantines exactly the rows in `sample/expected.json`. Edge cases are tested: duplicate keys, empty keys, empty optional links, a row with two bad parents, a row with its own failure and a bad parent, empty tables, `nan` as a float, bounds equal to min/max. Invalid configs and files stop with a `ConfigError` message and write nothing. |
| Part 1 requirements (20) | See the Part 1 table above. |
| Part 2 requirements (10) | Five components, see the Part 2 table above. |
| Proper code structure (5) | `main.ipynb` is the main program; classes and functions are in the `failiso` package, one module per job (config, checks, table, dataset, report, command line). |
| Meaningful names and formatting (5) | Descriptive snake_case names for modules, functions and variables, CapWords for classes; consistent formatting. |
| Docstrings, header information, comments (5) | Header docstring in every module; docstring on every class and function; comments explain design decisions. |
| Logical program flow (5) | Config -> load -> per-row checks -> parents-first propagation -> outputs; each step is one method or function, no duplicated logic. The notebook follows the same order with a short explanation before each step. |
| README and submission completeness (8) | This README: description, data source, structure, dependencies and kernel, Windows and Mac steps, requirement mapping, team and video sections. All files needed to run are in the repository. |
| Video (12) | See [Project Video](#project-video). |

## Group members

| Name | Email | Stevens ID |
|---|---|---|
| Atharva Sawant | asawant10@stevens.edu | 20041461 |
| Kevin Mudaliar | kmudalia@stevens.edu | 20043335 |
| Drishti Parekh | dparekh8@stevens.edu | 20044025 |

## Main contributions

| Member | Main contributions |
|---|---|
| Atharva Sawant | Built config validation, CSV loading, row checks, and failure propagation through linked tables; added clean and quarantine CSV outputs, reports, the command-line interface, and the summary chart; created the synthetic sample data and end-to-end tests; refactored the code into LinkedTable and LinkedDataset classes; wrote the main notebook, setup instructions, and requirement mapping. |
| Kevin Mudaliar | Improved CSV errors for files that are not UTF-8 and added a Latin-1 test; covered header-only tables through the command line; added `--quiet` and `--summary-json` options with tests and documentation; checked setup, tests, and notebook execution from a fresh Windows clone and corrected the README instructions. |
| Drishti Parekh | Fixed the link-column test in tests/test_table.py; added the missing CSV error example to the notebook and updated the README; created a table and chart to compare the impact of different failures; added the Olist dataset subset along with its configuration and generation script; wrote tests for the Olist dataset in tests/test_olist.py |

## Project Video

The team will record one demo of the full project after the implementation and checks are complete.
The unlisted YouTube link will be added before submission.
