# AI usage — Family Budget Tracker (Team 38)

We used AI tools in this project. Every result was checked by the person who used it.
Nothing below is copied without reading and running it.

| Who (student ID) | AI tool | What we used it for | What we checked or changed |
|---|---|---|---|
| 24B031614 | Claude | First version of `tests/test_acceptance.py` for the 12 acceptance test cases | Compared every test with the test case table, added the missing amount check in TC-12, ran the tests (12/12 passed) |
| 24B031614 | Claude | Drawing the use case, ER and architecture diagrams, formatting `docs/REQUIREMENTS.md` and `docs/ANALYSIS.md` | Took the use cases from the real role checks in the code (`_require_admin`) and the ER diagram from `sql/schema_postgres.sql`, checked the competitor facts on the app pages |
| 24B031614 | Claude | Checking the repository before the end-term | AI pointed out that `postgres_url.txt` with the database password was in the public repo; the file was removed and the team was asked to change the password |
| 24B030051 | DeepSeek | Code, tests and documentation: the three-language dictionary, the admin audit log, dashboard insights and the deployment files | Re-keyed every string to the real widgets, removed a selectbox format_func that broke the language switch, checked every screen in Streamlit AppTest in Russian and Kazakh, wrote five audit tests, reproduced the receipt defects (F-4 and F-5) with failing tests before fixing them, and replaced the real database password in docs/DEPLOY_RU.md with a placeholder |
| 24B031597 | DeepSeek (chat) | Draft of the automated suites `tests/qa/team_suite.py` and `tests/qa/team_extra_suite.py` — 36 acceptance cases and 26 cases for receipts, the monthly report, three languages and the duplicate guard | Rewrote every case against the real `BudgetService` API, ran both suites on several builds, dropped assertions on private helpers, replaced the temporary-folder setup that failed on my machine, and made cases print SKIP or NORUN instead of silently disappearing |
| 24B031597 | DeepSeek (chat) | Reviewing test output and writing `docs/qa/QA_REPORT.md` and `docs/qa/Kazakh_Localisation_Report.pdf` | Every number in the reports comes from a run I did and was compared with the JSON results; I removed the invented word «тіркелгі» after review, and corrected the defect list to the findings that were actually retested |
| 24B031597 | DeepSeek (chat) | Draft Kazakh and Russian wording and the category workbook `docs/qa/categories_kk_ru.xlsx` with `sql/category_names_kk.sql` | Kept natural Kazakh instead of calques, checked every string in the interface, confirmed that category names stay English in the database and are only translated for display, and reviewed the migration so it cannot delete rows |
| 24B031696 | ChatGPT | Understanding and reviewing database connection logic in core/db.py, SQL queries and data operations in core/services.py, receipt validation, and preparing database documentation.| Reviewed AI suggestions against the actual project code, checked database connection and query logic, and examined receipt validation rules for file type, file size, transaction type and ownership. |
| 24B031692 | Claude | Graphviz and matplotlib code for the five security diagrams in `docs/diagrams/`: architecture, data flow, sign-in sequence, defence in depth, database roles | Compared every box and arrow with the real files (`app.py`, `core/`, `sql/`), fixed file names and labels, and rendered the PNG files myself |
| 24B031692 | Claude | The idea to keep failed sign-in attempts in a `login_throttle` table instead of `st.session_state`, and a draft of `core/guard.py` | Connected it to `BudgetService.authenticate`, kept the same error message for a wrong e-mail and a wrong password, used only parameterised SQL; tested 5 wrong passwords, a new tab and the unlock, and checked `login_throttle` and `audit_log` in PostgreSQL |
| 24B031692 | Claude | A draft `Dockerfile` and the steps to deploy the container on the server | Added `.dockerignore` so `postgres_url.txt`, `.streamlit/secrets.toml` and `data/` never go into the image, used the shell form of `CMD` so the server's `PORT` works, built and ran the image locally, then deployed it and tested sign-in on the server |

## Rules we followed

* AI output is a draft. The person who uses it must understand it and be able to explain it.
* Code from AI is accepted only after the tests pass (`CHECK.bat`, `python selfcheck.py`).
* No passwords, keys or real user data are given to AI tools.
