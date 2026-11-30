# QA report — Team 38, Family Budget Tracker

**Author:** Abu Nurbol (24B031597) — Testing, Analytics & Integration
**Date:** 30 November 2026

## 1. What this report covers

The QA part of the project: an automated acceptance suite, a suite for the newer
features (receipts, monthly report, three languages, duplicate guard), the defects
found while running them, and the analytics workbook built on the seeded database.

## 2. Artefacts in this repository

| Artefact | Path |
|---|---|
| Acceptance suite, 36 cases | `tests/qa/team_suite.py` |
| New features and languages, 26 cases | `tests/qa/team_extra_suite.py` |
| How to run, expected numbers | `tests/qa/README.md` |
| Kazakh localisation report (PDF, English with Kazakh wording) | `docs/qa/Kazakh_Localisation_Report.pdf` |
| Categories in Kazakh and Russian | `docs/qa/categories_kk_ru.xlsx` |
| Optional migration: Kazakh category names in PostgreSQL | `sql/category_names_kk.sql` |

## 3. Current status

| Check | Result |
|---|---|
| Acceptance suite (36 cases) | 36/36 PASS |
| New features and languages (26 cases) | 26/26 PASS |
| Interface checks with Playwright-free Streamlit AppTest (18 checks) | 18/18 PASS |
| Language interface checks en / ru / kk | 11/11 PASS |
| Dictionary completeness | 0 missing keys in ru and kk |

## 4. Defects found and closed

| Id | What was wrong | Status |
|---|---|---|
| F-1 | A deactivated member could still write transactions | fixed, retested |
| F-4 | A receipt could be attached to an income transaction | fixed, retested |
| F-5 | A member could attach a receipt to another member's expense | fixed, retested |
| F-6 | The archive contained a nested older build | removed |
| F-2 | Double submit saved the same expense twice | fixed by the duplicate guard below |

## 5. New feature added (my part)

**Duplicate-expense guard.** Before inserting an expense the service looks for a row
with the same amount, category and date. If such a row exists the save is refused with
a clear message, and the form offers a checkbox for the rare case of a real second
purchase.

| Layer | Change |
|---|---|
| `core/services.py` | `find_similar_expense()`; `add_transaction(..., allow_duplicate=False)` raises `ValidationError(field="duplicate")` |
| `app.py` | checkbox «Бәрібір сақтау (бұл шынымен екінші сатып алу)» |
| `core/i18n.py` | `add.allow_duplicate`, `add.duplicate_warning` in en / ru / kk |

Covered by `TC-X-24`, `TC-X-25`, `TC-X-26`.

## 6. Known limitations

* **PostgreSQL** is verified at the schema level (contract 4/4 tables); the suites run
  on SQLite because every case needs an isolated database.
* **Kazakh wording** is checked for completeness, placeholders and encoding; the final
  meaning should be confirmed by a native speaker.
* **Long Kazakh words** change the layout of buttons and columns; this is checked by eye.
* The words inside the Streamlit file uploader are drawn by the component itself; the
  interface hides them and shows a translated line instead of translating them.
