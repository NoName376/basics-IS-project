# AI usage — Family Budget Tracker (Team 38)

We used AI tools in this project. Every result was checked by the person who used it.
Nothing below is copied without reading and running it.

| Who (student ID) | AI tool | What we used it for | What we checked or changed |
|---|---|---|---|
| 24B031614 | Claude | First version of `tests/test_acceptance.py` for the 12 acceptance test cases | Compared every test with the test case table, added the missing amount check in TC-12, ran the tests (12/12 passed) |
| 24B031614 | Claude | Drawing the use case, ER and architecture diagrams, formatting `docs/REQUIREMENTS.md` and `docs/ANALYSIS.md` | Took the use cases from the real role checks in the code (`_require_admin`) and the ER diagram from `sql/schema_postgres.sql`, checked the competitor facts on the app pages |
| 24B031614 | Claude | Checking the repository before the end-term | AI pointed out that `postgres_url.txt` with the database password was in the public repo; the file was removed and the team was asked to change the password |
| 24B030051 | _to fill: tool_ | _to fill: what for_ | _to fill: what was checked or changed_ |
| 24B031597 | DeepSeek (chat) | Draft of the automated suites `tests/qa/team_suite.py` and `tests/qa/team_extra_suite.py` — 36 acceptance cases and 26 cases for receipts, the monthly report, three languages and the duplicate guard | Rewrote every case against the real `BudgetService` API, ran both suites on several builds, dropped assertions on private helpers, replaced the temporary-folder setup that failed on my machine, and made cases print SKIP or NORUN instead of silently disappearing |
| 24B031597 | DeepSeek (chat) | Reviewing test output and writing `docs/qa/QA_REPORT.md` and `docs/qa/Kazakh_Localisation_Report.pdf` | Every number in the reports comes from a run I did and was compared with the JSON results; I removed the invented word «тіркелгі» after review, and corrected the defect list to the findings that were actually retested |
| 24B031597 | DeepSeek (chat) | Draft Kazakh and Russian wording and the category workbook `docs/qa/categories_kk_ru.xlsx` with `sql/category_names_kk.sql` | Kept natural Kazakh instead of calques, checked every string in the interface, confirmed that category names stay English in the database and are only translated for display, and reviewed the migration so it cannot delete rows |
| 24B031696 | ChatGPT | Understanding and reviewing database connection logic in core/db.py, SQL queries and data operations in core/services.py, receipt validation, and preparing database documentation.| Reviewed AI suggestions against the actual project code, checked database connection and query logic, and examined receipt validation rules for file type, file size, transaction type and ownership. |
| _ID_ | _to fill_ | _to fill_ | _to fill_ |

## Rules we followed

* AI output is a draft. The person who uses it must understand it and be able to explain it.
* Code from AI is accepted only after the tests pass (`CHECK.bat`, `python selfcheck.py`).
* No passwords, keys or real user data are given to AI tools.
