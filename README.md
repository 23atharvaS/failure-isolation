# Failure Isolation in Linked Datasets

AAI/CPE/EE 551 course project, Stevens Institute of Technology, December 2026.

## What it does

The program checks CSV tables linked by keys, such as customers → orders → payments. It validates each row, follows dependencies, and assigns one of three statuses:

| Status | Meaning |
|---|---|
| `clean` | The row and its parent records pass validation. |
| `failed` | The row breaks a rule or points to a missing parent. |
| `isolated` | The row passes its own checks but depends on a failed or isolated parent. |

Usable rows go to clean CSVs. Other rows go to quarantine CSVs with the reason and root failure. The program also writes a Markdown report and a stacked bar chart so data engineers and analysts can see how far each failure spread. It runs from `main.ipynb` or the command line.

Rules in a JSON config cover required values, types, ranges, allowed values, regular expressions, uniqueness, and duplicate keys. Config validation catches unknown rules, missing files or columns, unknown links, and link cycles before processing.

## Data and repository layout

- `sample/` contains a reproducible synthetic store dataset: 50 customers, 150 orders, and 200 payments. `sample/make_sample.py` uses seed 7 and plants known failures; `sample/expected.json` records the expected results.
- `data/olist/` contains a small linked subset of the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (CC BY-NC-SA 4.0). `data/olist/make_subset.py` rebuilds it from the original download.
- Input files and rules are specified in `sample/config.json` or `data/olist/config.json`. Each table has a CSV `file` and `key`, with optional parent `links` and per-column rules in `columns`. Paths are relative to the config file. To use your own CSVs, adapt one of these configs.

| Path | Purpose |
|---|---|
| `main.ipynb` | Main program: loads data, runs isolation, and shows results and error examples. |
| `failiso/config.py`, `checks.py`, `table.py`, `dataset.py` | Config validation, row checks, linked tables, and failure propagation. |
| `failiso/report.py`, `__main__.py` | Reports, output files, chart, and command-line entry point. |
| `sample/`, `data/olist/` | Synthetic and real-data inputs, configs, and generation scripts. |
| `tests/` | 75 Pytest tests, including sample and Olist end-to-end checks. |
| `requirements.txt`, `pytest.ini` | Dependencies and test configuration. |

Each run writes `results/clean/<table>.csv`, `results/quarantine/<table>.csv` (with `_status`, `_reason`, `_root`), `results/report.md`, and `results/summary.png`. The `results/` folder is generated locally and is not committed.

## Install and run

Use Python 3.12, 3.13, or 3.14 and Git. The examples use Python 3.14; substitute your installed version if needed. `requirements.txt` installs pandas for CSV processing, matplotlib for charts, Pytest for tests, and Notebook/IPython Kernel for Jupyter. The notebook kernel is named **Python (failiso)**.

### Windows

1. Install [Python](https://www.python.org/downloads/windows/) with **Add python.exe to PATH** selected, then install [Git](https://git-scm.com/download/win). Open **Command Prompt**.
2. Run these commands in order:

   ~~~bat
   git clone https://github.com/23atharvaS/failure-isolation.git
   cd failure-isolation
   py -3.14 -m venv .venv
   .venv\Scripts\activate.bat
   python -m pip install -r requirements.txt
   python -m ipykernel install --sys-prefix --name failiso --display-name "Python (failiso)"
   jupyter notebook main.ipynb
   ~~~

3. In the browser, select **Python (failiso)** if another kernel is shown, then choose **Run → Run All Cells**. The last cells show the report, chart, and error-handling examples. Wait for every cell to finish.
4. Stop Jupyter with `Ctrl+C` in Command Prompt. Keep the virtual environment active and run `python -m pytest`; the expected result is **75 passed**. Open `results\report.md`, `results\summary.png`, and the clean/quarantine CSVs to inspect the output.

If you reopen Command Prompt later, return to `failure-isolation` and run `.venv\Scripts\activate.bat` before running the program or tests.

### Mac

1. Install [Python](https://www.python.org/downloads/macos/) and Git (run `git --version`; macOS will offer the command-line tools if Git is missing). Open **Terminal**.
2. Run these commands in order:

   ~~~sh
   git clone https://github.com/23atharvaS/failure-isolation.git
   cd failure-isolation
   python3.14 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   python -m ipykernel install --sys-prefix --name failiso --display-name "Python (failiso)"
   jupyter notebook main.ipynb
   ~~~

3. Select **Python (failiso)** if needed and choose **Run → Run All Cells**. Wait for the report, chart, and error-handling examples.
4. Stop Jupyter with `Ctrl+C` in Terminal. Run `python -m pytest` in the active environment; the expected result is **75 passed**. Inspect `results/report.md`, `results/summary.png`, and the clean/quarantine CSVs.

If you reopen Terminal later, return to `failure-isolation` and run `source .venv/bin/activate` first.

### Command-line run

From the activated environment, you can run either dataset without Jupyter:

~~~sh
python -m failiso run sample/config.json --out results
python -m failiso run data/olist/config.json --out results/olist --summary-json
~~~

The command prints clean, failed, and isolated counts. `--summary-json` also writes `summary.json`; `--quiet` suppresses command output. Exit code 0 means all rows are clean, 1 means bad rows were found (expected for these demo datasets), and 2 means the config or an input file is invalid. For custom data, run `python -m failiso run path/to/config.json --out results/custom`.

## Course requirement mapping

### Part 1: all 10 components

| # | Requirement | Where it is met |
|---|---|---|
| 1 | Two related classes | `LinkedDataset` contains `LinkedTable` objects; both have constructors, attributes, and methods (`failiso/dataset.py`, `table.py`). |
| 2 | Two meaningful functions | `checks.row_failures()` validates rows; `config.load_config()` validates input; `report.write_outputs()` writes results. |
| 3 | Two advanced libraries | pandas reads and splits CSVs; matplotlib creates `summary.png`. |
| 4 | Two error scenarios and tests | Invalid config/link cycles and missing or unreadable CSVs raise `ConfigError`; tests cover these and other edge cases. |
| 5 | Data I/O | Reads JSON and CSVs; writes clean/quarantine CSVs, report, and chart. |
| 6 | Loops and conditionals | `LinkedDataset.isolate()` and `checks._column_failures()` use loops and branching. |
| 7 | Mutable and immutable types | Lists and dictionaries hold results/tables; strings and integers hold keys, reasons, and counts. |
| 8 | `__str__` and another overload | `LinkedTable`, `LinkedDataset`, and `RowResult` implement `__str__`; `__len__`, `__getitem__`, and `Link.__eq__` are also used. |
| 9 | Documentation | Modules have header docstrings; classes and functions have docstrings; comments explain key decisions. |
| 10 | `__name__` | `failiso/__main__.py` and `sample/make_sample.py` run as scripts without running on import. |

### Part 2: five components

| Component | Example |
|---|---|
| Comprehensions | List/set comprehensions in `checks.py` and a dictionary comprehension in `config.table_order()`. |
| Built-in modules | `json`, `re`, `graphlib`, `collections`, `argparse`, and others. |
| Generator expressions | `LinkedDataset.__len__()` and `report.counts()`. |
| Special function | `zip()` in `LinkedDataset.isolate()` and `report.plot_summary()`. |
| Set operations | Rule validation in `config._check_rules()` and bad-ID generation in `sample/make_sample.py`. |

### Grading rubric

| Area | Evidence |
|---|---|
| Correctness (20) | End-to-end sample results are checked against `sample/expected.json`; Olist and edge cases are covered by the 75 tests. |
| Part 1 (20) and Part 2 (10) | The tables above map each required component to code. |
| Code quality (20) | `main.ipynb` is the entry point; named modules separate config, checks, data, and reporting. Descriptive names, docstrings, comments, and the config → load → isolate → report flow keep the code readable. |
| README and completeness (8) | This file includes the data source, structure, environment, kernel, setup, run steps, requirement mapping, and team details. |
| Video (12) | One 3–4 minute project video: a 1–2 minute pitch followed by about 2 minutes of live program demonstration. Link below after recording. |

## Team

| Member | Email | Stevens ID | Main contributions |
|---|---|---|---|
| Atharva Sawant | asawant10@stevens.edu | 20041461 | Built config validation, row checks, linked-table propagation, outputs, CLI, synthetic data, notebook, tests, and setup documentation. |
| Kevin Mudaliar | kmudalia@stevens.edu | 20043335 | Improved CSV encoding errors, tested empty tables, added `--quiet` and `--summary-json` with tests, and checked the fresh-clone instructions. |
| Drishti Parekh | dparekh8@stevens.edu | 20044025 | Fixed the link-column test, added notebook error examples and failure-impact comparison, prepared the Olist subset, and tested it end to end. |

## Project Video

The team will record one 3–4 minute video: a 1–2 minute pitch followed by about 2 minutes of live program demonstration, without slides or screenshots. The unlisted YouTube link will be added here before submission.
