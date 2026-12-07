# QA suite — Team 38 / Family Budget Tracker

Automated acceptance and new-feature tests written by **Abu Nurbol (24B031597)**,
role: Testing, Analytics & Integration.

Both files create a **fresh SQLite database for every case** and call the public
`BudgetService` API — the same methods the Streamlit screens call. A test run does
not modify the repository.

## What is checked

| File | Cases | What it covers |
|---|---|---|
| `team_suite.py` | 36 | acceptance: registration, login and lockout, expenses and income, balance, limits, history filters, CSV export, roles, receipts, UAT scenarios |
| `team_extra_suite.py` | 26 | receipts (9), monthly report (3), languages en/ru/kk (11), duplicate-expense guard (3) |

## How to run

From the repository root, one command runs everything:

`at
RUN_TESTS.bat
`

It runs the 81 unit tests, the end-to-end self check and both QA suites. Manually:

```bat
python -m pip install -r requirements.txt
python -m pip install streamlit pandas
cd tests\qa
python team_suite.py
python team_extra_suite.py
```

## Expected numbers, and why they can differ

| Environment | Acceptance | Features |
|---|---|---|
| Full build, with `streamlit` installed | 36/36 PASS | 26/26 PASS |
| Repository, without `streamlit` | 31/36 PASS, 5 cases **NORUN** ("UI run not executed") | 12/26 PASS, 14 **SKIP** |

The five UI cases drive the real Streamlit app through `streamlit.testing.v1.AppTest`;
without the package they are reported as NORUN instead of failing silently.

`team_extra_suite.py` skips two groups honestly when the build does not have them yet:

* `TC-X-13 … TC-X-23` — languages, need `core/i18n_ui.py` (extended catalogue);
* `TC-X-24 … TC-X-26` — duplicate guard, need `allow_duplicate` in `add_transaction`.

A skip prints its reason, so nobody can mistake it for a pass.

## Where the numbers come from

Each case prints one line: id, suite, status and the measured value. The JSON in
`results/` keeps the same data for the report:

```
TC-T-14  Functional   PASS   Save three expenses of 0.10 and read the total
TC-X-24  Feature      SKIP   duplicate guard is not merged into this build yet
```
