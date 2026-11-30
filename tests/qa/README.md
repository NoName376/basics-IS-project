# QA suite — Team 38 / Family Budget Tracker

Automated acceptance and new-feature tests written by **Abu Nurbol (24B031597)**,
role: Testing, Analytics & Integration.

Both files create a **fresh SQLite database for every case** and call the public
`BudgetService` API — the same methods the Streamlit screens call. Nothing in the
repository is modified by a test run.

## What is checked

| File | Cases | What it covers |
|---|---|---|
| `team_suite.py` | 36 | acceptance: registration, login and lockout, expenses and income, balance, limits, history filters, CSV export, roles, receipts, UAT scenarios |
| `team_extra_suite.py` | 26 | receipts (9), monthly report (3), languages en/ru/kk (11), duplicate-expense guard (3) |

## How to run

```bat
cd tests\qa
python team_suite.py
python team_extra_suite.py
```

Expected on the current build: `36/36` and `26/26`. Results are written to
`tests/qa/results/*.json` and the exit code is non-zero when a case fails, so the
suite can be used in CI.

## Requirements

* Python 3.11+ and the project requirements (`pip install -r requirements.txt`).
* `team_extra_suite.py` imports `core/i18n_ui.py` — the extended translation
  catalogue (table headers, months, service messages, report lines). If that file
  is not in the build, the language cases cannot run.

## Where the numbers come from

Every case prints one line: id, suite, PASS/FAIL and the measured value.
The JSON file keeps the same data for the report, for example:

```
TC-T-14  Functional   PASS   Save three expenses of 0.10 and read the total
TC-X-24  Feature      PASS   Save the same expense twice by accident
```
