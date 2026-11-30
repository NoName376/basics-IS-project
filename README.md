**Lecture:** Monday 16:00-19:00 · **Group:** 38, Family Budget Tracker · **Team:** 38 · **Project:** Family Budget Tracker

| Student ID | GitHub | Contribution |
|---|---|---|
| 24B030051 | MneLEEEn | Application code: screens, business logic, security, three languages, audit log, unit tests, demo data |
| 24B031696 | bayandiyevalibek-wq | PostgreSQL database: schema, demo data, receipts table, database documentation |
| 24B031692 | NoName376 | Architecture and security requirements, repository setup |
| 24B031597 | nurbolik | Testing: 31 test cases and defect reports |
| 24B031614 | purpeetc | Requirements, use case / ER / architecture diagrams, competitor analysis and SWOT, acceptance tests |

**What the system does:** a shared family budget. Every member signs in to one family workspace,
adds income and expenses, and sees the same balance, budgets and history.

**How to run:**

```
python -m pip install -r requirements.txt
python seed_demo.py --reset
streamlit run app.py
```

Open http://localhost:8501 · demo admin `arman@family.kz` / `Demo1234` · demo member `aigerim@family.kz` / `Demo1234`
(Windows: `START.bat`). More details below.

| Demo component | Status | Where |
|---|---|---|
| 5+ functions | Works | register / join, log in, add income and expense, dashboard and budgets, history and CSV export, receipts |
| Multi-language (EN / RU / KZ) | Works | `core/i18n.py`, selector in the sidebar |
| Search | Works | History screen, `list_transactions(search=...)` in `core/services.py` |
| Admin panel | Works | Categories & budgets, Family members, Audit log (admin only) |

Docs: [docs/ANALYSIS.md](docs/ANALYSIS.md) (aim, objectives, competitors, SWOT, diagrams) ·
[docs/REQUIREMENTS.md](docs/REQUIREMENTS.md) · [AI_USAGE.md](AI_USAGE.md)

---# Family Budget Tracker

**Lecture:** Mon 16.00 - 19.00
**Group:** ____ (to fill: group number and name)
**Team:** 8
**Project:** Family Budget Tracker
**Repository:** https://github.com/NoName376/basics-IS-project

## Team

| Student ID | GitHub username | Contribution |
|---|---|---|
| 24B030051 | MneLEEEn | Application & Development: five screens, registration and invite code, login and lockout, add transaction, business logic, database connection, history with search and CSV; three languages, admin audit panel, dashboard insights, deployment files |
| 24B031696 | bayandiyevalibek-wq | Data & Database: schema and receipts table, cloud database, data import, storage checks |
| 24B031597 | nurbolik | Testing, Analytics & Integration: 36 team tests, acceptance report, integration of the database and the interface |
| 24B031614 | purpeetc | Systems Analysis & Requirements: requirements document, 12 acceptance tests, use-case and ER diagrams |
| 24B031692 | NoName376 | Architecture & Security: password hashing, roles and access checks, repository and deployment |

## What the system does

One family workspace for money. Every member signs in and records income or expenses; everyone
sees the same balance immediately. The admin sets monthly limits per category, manages members and
reads the audit log. The interface works in English, Russian and Kazakh.

## How to run

```bat
START.bat
```

or manually:

```bat
python -m pip install -r requirements.txt
streamlit run app.py
```

The browser opens at http://localhost:8501. Without a database URL the application creates
`data/family_budget.db` (SQLite) with the same tables, so the demo runs on any laptop.

Demo accounts after `python seed_demo.py --reset`:

| Role | E-mail | Password |
|---|---|---|
| Family admin | `arman@family.kz` | `Demo1234` |
| Family member | `aigerim@family.kz` | `Demo1234` |

Checks before a demo: `python -m unittest discover -s tests` (74 tests) and `python selfcheck.py`
(10 end-to-end checks).

## Demo components

| Component | Status | Where it lives |
|---|---|---|
| 5 or more functions | Works | Registration, login with lockout, add income/expense with receipt, category limits, history with search and CSV, monthly report, audit log, members and roles |
| Multi-language | Works | `core/i18n.py`: English, Russian, Kazakh; switch on the login screen and in the sidebar; month names and the audit page included |
| Search | Works | `render_history`: search by note or category together with period, type and category filters |
| Admin panel | Works | `render_categories`, `render_members`, `render_audit`: limits, roles, audit log with filters and CSV export |

## Project documents

Aim, objectives, competitor analysis, SWOT: `docs/ANALYSIS.md` and `docs/REQUIREMENTS.md`.
Diagrams: `docs/use_case_diagram.png`, `docs/er_diagram.png`, `docs/architecture.png`.
AI usage: `AI_USAGE.md`.

---

## 1. What is implemented

| Assigned item (my part) | Where it lives | Status |
|---|---|---|
| User interface | `app.py` (5 screens, one visual language) | Done |
| Registration (new family + invite code) | `core/services.py` → `register_family`, `join_family` | Done |
| Login / session / lockout | `core/security.py`, `render_auth` in `app.py` | Done |
| Add transaction (income & expense) | `render_add_transaction`, `BudgetService.add_transaction` | Done |
| Business logic (balance, budgets, savings rate) | `core/services.py` | Done |
| Database connection (PostgreSQL + SQLite demo) | `core/db.py`, `sql/schema_postgres.sql` | Done |
| Transaction history (filters, search, CSV) | `render_history`, `core/export.py` | Done |

Extra, because the neighbours need it: family members and roles (Abdulaziz's access-control
section), category limits and monthly analytics (Abu's analytics section), and validation
rules (Ali's requirements section).

## 2. Run it

Windows, one click (installs everything on the first run):

```bat
START.bat
```

`CHECK.bat` runs the 48 unit tests and the 10 end-to-end checks — use it before the lesson.

Manual way:

```bat
python -m pip install -r requirements.txt
streamlit run app.py
```

The browser opens at `http://localhost:8501`.

Without `DATABASE_URL` the app creates `data/family_budget.db` (SQLite) — same tables, same
queries, so the demo works even if PostgreSQL is not installed on the presentation laptop.

### Demo data

```bat
python seed_demo.py --reset
```

| Role | E-mail | Password |
|---|---|---|
| Family admin | `arman@family.kz` | `Demo1234` |
| Family member | `aigerim@family.kz` | `Demo1234` |

Six months of realistic transactions, 111 records, budgets already partly used.

## 3. Connect PostgreSQL (team database)

1. Install PostgreSQL 18 and remember the `postgres` password.
2. Create `postgres_url.txt` in this folder with one line:
   `postgresql://postgres:YOUR_PASSWORD@localhost:5432/family_budget`
   (special characters in the password must be percent-encoded: `%` → `%25`, `@` → `%40`).
3. Double-click **`SETUP_POSTGRES.bat`**. It creates the database, loads `sql/schema_postgres.sql`,
   imports Alibek's records from his `data.sql` and writes `postgres_url.txt`.
4. Check: `python tools/db_check.py` → OK, `python selfcheck.py` → 10/10, `START.bat` → the
   sidebar shows **Backend: PostgreSQL**.

Manual alternative:

```bat
createdb -U postgres family_budget
psql -U postgres -d family_budget -f sql\schema_postgres.sql
set /p DATABASE_URL=<postgres_url.txt
python tools\import_alibek.py --schema "schema.sql" --data "data.sql"
```

The schema is created automatically on start (`Database.init_schema`), so the `psql` step is
optional. The sidebar shows which backend is active, so it is obvious during the demo.

## 4. How the code is organised

```
app.py                  Streamlit screens; no SQL, no business rules
core/
  config.py             environment settings (DATABASE_URL, currency)
  db.py                 one SQL dialect for two backends, integer cents
  security.py           PBKDF2 hashing, password policy, invite codes
  validators.py         amount/date/text rules, money formatting
  services.py           use cases, permissions, balance and budget queries
  export.py             CSV export
  presentation.py       HTML for budget bars and the 6-month chart
sql/
  schema_postgres.sql   production schema
  schema_sqlite.sql     identical schema for the demo
tools/
  db_check.py           checks any database against the schema contract
  abu_conformance.py    re-runs Abu's 9 defects against this build
  abu_cases.py          runs all 31 of Abu's test cases against this build
  import_alibek.py      imports Alibek's dump into the application schema
  migrate_data.py       copies all records between two PostgreSQL databases
docs/
  DB_CONTRACT.md        tables and columns the application expects
  ABU_31_CASES_RU.md    result of the 31-case run on the team build
  ABU_TEAM_SUITE_RU.md  result of Abu's 36-case suite and the TC-T-29 fix
  ALIBEK_INTEGRATION_RU.md  schema differences, connection string, migration plan
  TEAM_REQUESTS_RU.md   ready-to-send messages to Alibek and Abu
  DEMO_SCENARIO_RU.md   what to click and say at the weekly check
tests/test_core.py      48 unit tests
selfcheck.py            10 end-to-end checks of the data path
seed_demo.py            demo family generator
```

The application never builds SQL in the user interface. Screens call `BudgetService`, the
service calls the database layer, and every statement uses parameters (`?` → `%s`), so user
text can never change the query.

## 5. Data model (4 tables)

```
families 1 ──< users
    │            │
    │            └──< transactions >── categories
    └──────────────────────────────────┘
```

* `families` — one budget per family, 6-character invite code.
* `users` — e-mail (unique), PBKDF2 hash, role `admin`/`member`, active flag.
* `categories` — `expense` or `income`, optional monthly limit in cents.
* `transactions` — amount in **integer cents**, date, note, author, category.

Money is stored as `BIGINT` cents instead of `FLOAT`. `0.1 + 0.2` in floating point is not
`0.3`; with integers the balance is exact at any number of records. That decision is also
documented for the data-dictionary section of the team report.

## 6. Rules enforced before a write

| Rule | Implemented in | Message shown to the user |
|---|---|---|
| Amount > 0, max 2 decimals | `parse_amount` | "Amount must be greater than zero." |
| Date not in the future, not older than 10 years | `parse_date` | "The date cannot be in the future." |
| Category belongs to the family and matches the type | `add_transaction` | "…is a income category, not expense." |
| Only admin changes categories, limits, members | `_require_admin` | "Only the family admin can do this." |
| Member deletes only own rows | `delete_transaction` | "You can delete only your own transactions." |
| Last active admin cannot be removed | `set_member_active` | "The family must keep at least one active admin." |
| E-mail unique, password ≥ 8 chars with letter + digit | `_check_identity` | listed problems |

## 7. Security decisions (hand-over to Abdulaziz)

* PBKDF2-HMAC-SHA256, 260 000 iterations, 16-byte random salt per user → a stolen table
  cannot be reversed with a rainbow table.
* `hmac.compare_digest` for hash comparison; the login always hashes, so a wrong e-mail and a
  wrong password take the same time (no user enumeration).
* Five failed attempts lock the form for 60 seconds.
* Session holds the user **without** the password hash; the role is re-read from the database
  on every rerun, so a deactivated member is locked out immediately.
* All SQL is parameterised; category names and notes are HTML-escaped before rendering.
* The invite code is the only way into a family; it is generated from an alphabet without
  ambiguous characters.

Not done yet (next iteration): TLS termination, database backups, audit log of deletions.

## 8. Tests

```bat
python -m unittest discover -s tests -v   :: 62 tests
python selfcheck.py                       :: 10 end-to-end checks
python tools/abu_conformance.py           :: Abu's 9 defects, re-checked here
python tools/db_check.py                  :: database matches the schema contract
```

Both run without Streamlit, PostgreSQL or a browser. `selfcheck.py` walks the same sequence
the screens perform and prints PASS/FAIL for each step — useful right before the lesson.

## 9. Known limitations

* SQLite is a demo fallback; the team database is PostgreSQL.
* No password reset by e-mail (no mail server in the project scope).
* CSV export only; PDF report is a later task.
* The UI is optimised for a laptop browser, not for a phone.

## 10. Team interfaces

* **Alibek (database):** needs `DATABASE_URL` and must run `schema_postgres.sql`. Column names
  in section 5 are the contract between the ERD and the application.
* **Abdulaziz (architecture/security):** section 7 is the implemented part of his security
  description; the data flow is UI → service → repository → PostgreSQL.
* **Abu (testing):** `selfcheck.py` and section 6 give ready test cases with expected messages.
* **Ali (requirements):** section 6 maps FR-01…FR-04 to code locations for the acceptance
  criteria.
