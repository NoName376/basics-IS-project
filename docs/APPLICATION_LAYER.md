# Application layer

Owner: Akhmetshiev Arman (24B030051), Application & Development.

This document describes the part of the system that talks to the family: the screens, the
translations, the audit log and the dashboard insights. Everything here calls the service
layer; no screen runs SQL.

## 1. Screens (`app.py`)

| Screen | Function | Line | What the user does |
|---|---|---|---|
| Dashboard | `render_dashboard` | 405 | Sees the month, balance, budget alerts and recent activity |
| Add transaction | `render_add_transaction` | 517 | Records an income or an expense, optionally with a receipt |
| History | `render_history` | 636 | Filters, searches and exports the shared record |
| Search | `render_search` | 752 |
| Categories & budgets | `render_categories` | 824 | Admin sets a monthly limit per category |
| Family members | `render_members` | 907 | Admin manages roles, access and the invite code |
| Audit log | `render_audit` | 986 | Admin reads who changed what and when |

The navigation hides the admin screens from a member, but the real check is on the server:
`BudgetService._require_admin` re-reads the user before every write.

## 2. Translations (`core/i18n.py`)

- `TRANSLATIONS` keeps one entry per key with `en`, `ru` and `kk`.
- `t(key, language, **params)` returns the text and fills `{placeholders}`; a missing
  translation falls back to English, so a half-finished language cannot break a screen.
- `month_label()` returns the month name in the chosen language, because `strftime`
  always answers in English.
- `missing_keys()` and `placeholder_mismatches()` are checks for the test suite: the first
  finds a key without a language, the second finds a translation that lost a `{value}`.

To add a language: add the code to `LANGUAGES`, add the name to `TRANSLATIONS` for every
key, and run the tests - both checks will point at anything forgotten.

## 3. Audit log (`core/services.py`)

- `_audit()` writes one row per change: family, author, action, record and a short summary.
  It is wrapped in a guarded block on purpose - a broken log must not block a user.
- `list_audit()` reads the log for the admin only and applies the period, action and member
  filters.
- Nine actions are recorded: `transaction.create`, `transaction.delete`, `category.create`,
  `category.limit`, `category.archive`, `category.delete`, `member.role`, `member.active`,
  `receipt.attach`.

To add an event: call `self._audit(actor, "action.name", "entity", id, "details")` after
the write, and add the label to `ACTION_KEYS` in `app.py`.

## 4. Insights (`core/insights.py`)

`build_insights()` turns the month into up to four sentences: month over month, the largest
category, an unusually large expense (three times the median), the forecast against the
sum of limits, and the savings rate. The text lives in the translations, so the same numbers
read naturally in three languages.

## 5. Checks

```
python -m unittest discover -s tests     # 88 tests
python selfcheck.py                      # 10 end-to-end checks
```

The translation tests, the audit tests and the insight tests belong to this layer. Streamlit
AppTest additionally renders every screen in Russian and Kazakh and fails on any exception.
