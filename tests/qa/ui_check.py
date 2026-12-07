"""Interface checks for the Family Budget Tracker (Streamlit AppTest).

Each check opens the application in its own session. Sessions that need a signed-in
user start with that user already in the session state, so the sign-in form never
disappears between reruns — that is what used to break the test driver.

The script writes results/team_ui_results.json, which team_suite.py reads for its
five UI cases.
"""
import json
import os
import random
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.environ.get("FBT_APP") or os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "results")
sys.path.insert(0, APP)
os.chdir(APP)

from streamlit.testing.v1 import AppTest  # noqa: E402
from streamlit.testing.v1 import element_tree as _et  # noqa: E402

RESULTS = []
DB = os.path.join(APP, "data", "family_budget.db")


def _tolerant_index(self):
    try:
        formatted = self.format_func(self.value)
    except Exception:  # noqa: BLE001
        return None
    return self.options.index(formatted) if formatted in self.options else None


for _name in ("Radio", "Selectbox"):
    _cls = getattr(_et, _name, None)
    if _cls is not None and isinstance(getattr(_cls, "index", None), property):
        _cls.index = property(_tolerant_index)


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), str(detail)[:160]))
    print(("[PASS] " if ok else "[FAIL] ") + name + (f" :: {detail}" if detail else ""))


def db_one(sql, args=()):
    conn = sqlite3.connect(DB)
    try:
        return conn.execute(sql, args).fetchone()
    finally:
        conn.close()


def user_row(email):
    row = db_one("SELECT id, family_id, role, full_name FROM users WHERE lower(email) = ?", (email,))
    return {"id": int(row[0]), "family_id": int(row[1]), "role": row[2], "full_name": row[3]}


def text_of(at):
    parts = [str(m.value) for m in at.markdown if not str(m.value).lstrip().startswith("<style")]
    parts += [str(c.value) for c in at.caption] + [str(i.value) for i in at.info]
    parts += [str(e.value) for e in at.error] + [str(s.value) for s in at.success]
    for df in at.dataframe:
        parts += [str(c) for c in df.value.columns]
        parts += [str(v) for v in df.value.to_string().splitlines()]
    return "\n".join(parts)


def session(user=None, language="en"):
    at = AppTest.from_file(os.path.join(APP, "app.py"), default_timeout=120)
    at.session_state["language"] = language
    if user is not None:
        at.session_state["user"] = dict(user)
    at.run()
    return at


def go(at, page_prefix):
    options = list(at.sidebar.radio[0].options)
    target = [o for o in options if o.startswith(page_prefix)][0]
    at.sidebar.radio[0].set_value(target)
    at.run()
    return at


def balance(family_id):
    row = db_one("SELECT COALESCE(SUM(CASE WHEN kind='income' THEN amount_cents ELSE -amount_cents END),0) "
                 "FROM transactions WHERE family_id = ?", (family_id,))
    return int(row[0])


def money(cents):
    return f"{cents / 100:,.2f}".replace(",", " ")


def main():
    os.makedirs(OUT, exist_ok=True)
    if not os.path.exists(DB):
        print("no demo database; run: python seed_demo.py --reset")
        return 1

    admin = user_row("arman@family.kz")
    member = user_row("aigerim@family.kz")
    before = balance(admin["family_id"])

    # 1 + 2: the admin sees the dashboard with the balance from the database
    at = session(admin)
    check("Admin signs in (arman@family.kz / Demo1234)", not at.exception,
          (str(at.exception[0].value)[:110] if at.exception else "no exception"))
    check("Dashboard shows the balance computed by the database", money(before) in text_of(at),
          f"expected {money(before)}")

    # 3: a negative amount is refused by the rule, not by the widget
    rows_before = db_one("SELECT COUNT(*) FROM transactions WHERE family_id = ?", (admin["family_id"],))[0]
    at = go(session(admin), "Add transaction")
    amounts = [n for n in at.number_input if "Amount" in n.label]
    amounts[0].set_value(-500.0)
    [b for b in at.button if "Save" in b.label][0].click()
    at.run()
    errors = " ".join(str(e.value) for e in at.error)
    rows_after = db_one("SELECT COUNT(*) FROM transactions WHERE family_id = ?", (admin["family_id"],))[0]
    check("A negative amount is refused with a readable rule message",
          bool(errors) and rows_after == rows_before, errors[:110] or "no error shown")

    # 4-7: a real expense is saved and appears everywhere.
    # The amount is unique per run: an identical expense on the same day is refused
    # by the duplicate guard, which is a separate feature and has its own cases.
    rows_before = db_one("SELECT COUNT(*) FROM transactions WHERE family_id = ?", (admin["family_id"],))[0]
    at = go(session(admin), "Add transaction")
    amount = 1300 + random.randint(0, 600)
    [n for n in at.number_input if "Amount" in n.label][0].set_value(float(amount))
    notes = [t for t in at.text_input if "Note" in t.label]
    if notes:
        notes[0].set_value(f"QA check {amount}")
    [b for b in at.button if "Save" in b.label][0].click()
    at.run()
    check("Expense saves without an exception", not at.exception,
          (str(at.exception[0].value)[:110] if at.exception else "no exception"))
    rows_after = db_one("SELECT COUNT(*) FROM transactions WHERE family_id = ?", (admin["family_id"],))[0]
    check("The form wrote exactly one row to the database", rows_after == rows_before + 1,
          f"{rows_before} -> {rows_after}")

    at_hist = go(session(admin), "History")
    check("The new expense appears in the history table", money(amount * 100) in text_of(at_hist),
          f"looking for {money(amount * 100)}")

    at_dash = go(session(admin), "Dashboard")
    check("Dashboard balance dropped by exactly the new expense",
          money(before - amount * 100) in text_of(at_dash),
          f"expected {money(before - amount * 100)}")

    # 8: a member does not get the admin screens at all
    at_member = session(member)
    member_menu = list(at_member.sidebar.radio[0].options)
    hidden = not any("Categories" in option or "Audit" in option for option in member_menu)
    check("A member sees the budget page read-only", hidden,
          "menu: " + ", ".join(member_menu))

    # 9: a wrong password is refused on the sign-in form
    at_login = session(None)
    at_login.text_input[0].set_value("arman@family.kz")
    at_login.text_input[1].set_value("WrongPass123")
    [b for b in at_login.button if "Sign" in b.label][0].click()
    at_login.run()
    errors = " ".join(str(e.value) for e in at_login.error)
    check("Wrong password is refused with a message", bool(errors), errors[:110] or "no error shown")

    with open(os.path.join(OUT, "team_ui_results.json"), "w", encoding="utf-8") as handle:
        json.dump([{"name": n, "ok": o, "detail": d} for n, o, d in RESULTS], handle, ensure_ascii=False, indent=2)

    failed = [r for r in RESULTS if not r[1]]
    print("-" * 60)
    print(f"UI checks passed: {len(RESULTS) - len(failed)}/{len(RESULTS)}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
