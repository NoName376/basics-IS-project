"""Execute my acceptance suite against the team build (Akhmetshiev Arman's app).

The suite imports the team's own service layer, creates a fresh SQLite database
for every case, and checks the rules from the Task 7 data dictionary. Nothing in
the team repository is modified: the tests only call its public API, the same one
the Streamlit screens call.
"""
import json
import os
import uuid
import sqlite3
import sys
import tempfile
import traceback
from datetime import date, timedelta
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.environ.get("FBT_APP")
                       or os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "results")
sys.path.insert(0, APP)

from core.db import DatabaseError, Database  # noqa: E402
from core.services import (  # noqa: E402
    AccessDenied, AppError, AuthError, BudgetService, ConflictError, NotFound,
)
from core.validators import ValidationError  # noqa: E402

TODAY = date(2026, 11, 2)


class Ctx:
    """One isolated team-build database with a registered family."""

    def __init__(self):
        base = os.path.join(OUT, "tmp")
        os.makedirs(base, exist_ok=True)
        self.tmp = os.path.join(base, "case_" + uuid.uuid4().hex[:10])
        os.makedirs(self.tmp, exist_ok=True)
        self.path = os.path.join(self.tmp, "test.db")
        self.db = Database(sqlite_path=self.path)
        self.db.init_schema()
        self.svc = BudgetService(self.db)
        self.admin = self.svc.register_family("Test Family", "Test Admin", "admin@test.kz", "Passw0rd1")
        self.family = self.admin["family_id"]
        self.cats = {c["name"]: c for c in self.svc.list_categories(self.family)}
        # base data every case starts from
        self.svc.add_transaction(self.admin, "income", 330000, self.cats["Salary"]["id"], "2026-10-01")
        self.svc.add_transaction(self.admin, "expense", 2500, self.cats["Food"]["id"], "2026-10-10")

    def add_expense(self, amount, category="Food", day="2026-10-12", actor=None, note=""):
        """Add an expense. Repeats are allowed on purpose here: these cases check
        totals, rounding and codes with equal amounts, while the duplicate guard
        has its own cases (TC-X-24..26)."""
        try:
            return self.svc.add_transaction(actor or self.admin, "expense", amount,
                                            self.cats[category]["id"], day, note)
        except ValidationError as exc:
            if getattr(exc, "field", "") != "duplicate":
                raise
            return self.svc.add_transaction(actor or self.admin, "expense", amount,
                                            self.cats[category]["id"], day, note,
                                            allow_duplicate=True)

    def rows(self):
        return self.db.query("SELECT * FROM transactions WHERE family_id = ?", (self.family,))

    def close(self):
        try:
            for f in Path(self.tmp).glob("*"):
                try:
                    f.unlink()
                except OSError:
                    pass
            Path(self.tmp).rmdir()
        except OSError:
            pass


def _ok(cond, detail):
    return ("PASS" if cond else "FAIL", detail)


def _rejected(fn):
    """Run fn and report whether a user-facing rule error was raised."""
    try:
        fn()
        return False, "no error raised"
    except (ValidationError, AppError) as exc:
        return True, f"{type(exc).__name__}: {getattr(exc, 'message', str(exc))}"
    except Exception as exc:  # an unexpected crash is not a rule rejection
        return False, f"unexpected {type(exc).__name__}: {exc}"


# ------------------------------------------------------------------ functional
def f01(c):
    new_id = c.add_expense(2500)
    s = c.svc.month_summary(c.family, 2026, 10)
    return _ok(isinstance(new_id, int) and new_id > 0 and s["expense_cents"] == 500000,
               f"id={new_id}, October expense={s['expense_cents']} cents")


def f02(c):
    ok, msg = _rejected(lambda: c.add_expense(""))
    return _ok(ok and "required" in msg.lower(), msg)


def f03(c):
    ok, msg = _rejected(lambda: c.add_expense(-500))
    return _ok(ok and ("greater than zero" in msg.lower() or "positive" in msg.lower()), msg)


def f04(c):
    ok, msg = _rejected(lambda: c.add_expense(0))
    return _ok(ok, msg)


def f05(c):
    ok, msg = _rejected(lambda: c.add_expense("two thousand"))
    return _ok(ok, msg)


def f06(c):
    future = (date.today() + timedelta(days=30)).isoformat()
    ok, msg = _rejected(lambda: c.add_expense(900, day=future))
    return _ok(ok and "future" in msg.lower(), msg)


def f07(c):
    ok, msg = _rejected(lambda: c.add_expense(900, day="10/10/2026"))
    return _ok(ok and "YYYY-MM-DD" in msg, msg)


def f08(c):
    new_id = c.svc.create_category(c.admin, "Pets", "expense")
    c.svc.archive_category(c.admin, new_id)
    ok, msg = _rejected(lambda: c.svc.add_transaction(c.admin, "expense", 1200, new_id, "2026-10-12"))
    return _ok(ok, msg)


def f09(c):
    ok, msg = _rejected(lambda: c.svc.add_transaction(c.admin, "expense", 1200, 999999, "2026-10-12"))
    return _ok(ok, msg)


def f10(c):
    c.add_expense("12345.67", day="2026-10-13")
    row = c.db.query_one("SELECT amount_cents FROM transactions WHERE occurred_on = '2026-10-13'")
    return _ok(row and row["amount_cents"] == 1234567, f"stored={row['amount_cents'] if row else None} cents")


def f11(c):
    c.svc.add_transaction(c.admin, "income", 30000, c.cats["Freelance"]["id"], "2026-10-15")
    s = c.svc.month_summary(c.family, 2026, 10)
    return _ok(s["income_cents"] == 36000000, f"income={s['income_cents']} cents")


def f12(c):
    s = c.svc.month_summary(c.family, 2026, 10)
    ok = s["balance_cents"] == s["income_cents"] - s["expense_cents"] == 32750000
    return _ok(ok, f"income={s['income_cents']}, expense={s['expense_cents']}, balance={s['balance_cents']}")


def f13(c):
    rows = c.svc.category_breakdown(c.family, 2026, 10)
    total = sum(r["total_cents"] for r in rows)
    s = c.svc.month_summary(c.family, 2026, 10)
    ok = total == s["income_cents"] + s["expense_cents"] and all(r["name"] for r in rows)
    return _ok(ok, f"breakdown={total}, summary={s['income_cents'] + s['expense_cents']}, rows={len(rows)}")


def f14(c):
    for _ in range(3):
        c.add_expense("0.10", day="2026-10-20")
    s = c.svc.month_summary(c.family, 2026, 10)
    return _ok(s["expense_cents"] == 250000 + 30, f"expense={s['expense_cents']} cents (expected 250030)")


def f15(c):
    before = len(c.rows())
    _rejected(lambda: c.add_expense(-1))
    after = len(c.rows())
    return _ok(after == before, f"rows {before} -> {after}")


# ----------------------------------------------------------------- integration
def i01(c):
    c.add_expense("1234.56", day="2026-10-14")
    row = c.db.query_one("SELECT amount_cents, kind FROM transactions WHERE occurred_on = '2026-10-14'")
    return _ok(row and row["amount_cents"] == 123456 and row["kind"] == "expense",
               f"raw row={dict(row) if row else None}")


def i02(c):
    try:
        c.db.execute(
            "INSERT INTO transactions (family_id, user_id, category_id, kind, amount_cents, occurred_on, note) "
            "VALUES (?, ?, ?, 'expense', -100, '2026-10-14', '')",
            (c.family, c.admin["id"], c.cats["Food"]["id"]))
        return "FAIL", "the database accepted a negative amount"
    except Exception as exc:
        return "PASS", f"database rejected the row: {type(exc).__name__}"


def i03(c):
    ok1, msg = _rejected(lambda: c.svc.register_family("Second", "Dup", "ADMIN@test.kz", "Passw0rd1"))
    users = c.db.scalar("SELECT COUNT(*) FROM users WHERE lower(email) = 'admin@test.kz'")
    return _ok(ok1 and users == 1, f"{msg}, users with that e-mail={users}")


def i04(c):
    try:
        c.db.execute(
            "INSERT INTO transactions (family_id, user_id, category_id, kind, amount_cents, occurred_on, note) "
            "VALUES (?, ?, 999999, 'expense', 500, '2026-10-14', '')",
            (c.family, c.admin["id"]))
        return "FAIL", "foreign key was not enforced"
    except Exception as exc:
        return "PASS", f"foreign key rejected the row: {type(exc).__name__}"


def i05(c):
    c.add_expense(800, day="2026-10-16")
    nulls = c.db.scalar(
        "SELECT COUNT(*) FROM transactions t LEFT JOIN categories c ON c.id = t.category_id "
        "WHERE c.name IS NULL AND t.family_id = ?", (c.family,))
    return _ok(nulls == 0, f"rows without a category: {nulls}")


def i06(c):
    c.add_expense(5100, day="2026-10-05")
    s = c.svc.month_summary(c.family, 2026, 10)
    row = c.db.query(
        "SELECT kind, SUM(amount_cents) AS total FROM transactions "
        "WHERE family_id = ? AND occurred_on BETWEEN '2026-10-01' AND '2026-10-31' GROUP BY kind", (c.family,))
    sql = {r["kind"]: int(r["total"]) for r in row}
    ok = s["income_cents"] == sql.get("income", 0) and s["expense_cents"] == sql.get("expense", 0)
    return _ok(ok, f"service={s['income_cents']}/{s['expense_cents']}, sql={sql}")


def i07(c):
    c.add_expense(3200, day="2026-10-20")
    fresh = Database(sqlite_path=c.path)
    svc2 = BudgetService(fresh)
    rows = svc2.list_transactions(c.family, start=date(2026, 10, 20), end=date(2026, 10, 20))
    return _ok(len(rows) == 1 and rows[0]["amount_cents"] == 320000,
               f"rows after reopening the file: {len(rows)}")


def i08(c):
    c.add_expense(1500, day="2026-09-15")
    sep = c.svc.month_summary(c.family, 2026, 9)
    oct_ = c.svc.month_summary(c.family, 2026, 10)
    ok = sep["expense_cents"] == 150000 and oct_["expense_cents"] == 250000
    return _ok(ok, f"September={sep['expense_cents']} cents, October={oct_['expense_cents']} cents")


def i09(c):
    note = "Магнум, продукты на неделю"
    c.add_expense(2100, day="2026-10-18", note=note)
    row = c.svc.list_transactions(c.family, start=date(2026, 10, 18), end=date(2026, 10, 18))[0]
    return _ok(row["note"] == note, f"note read back={row['note']!r}")


def i10(c):
    try:
        c.db.insert(
            "INSERT INTO transactions (family_id, user_id, category_id, kind, amount_cents, occurred_on, note) "
            "VALUES (?, ?, 777777, 'expense', 500, '2026-10-14', '')",
            (c.family, c.admin["id"]))
        return "FAIL", "orphan row was committed"
    except Exception as exc:
        orphan = c.db.scalar("SELECT COUNT(*) FROM transactions WHERE category_id = 777777")
        return _ok(orphan == 0, f"{type(exc).__name__}, orphans after rollback={orphan}")


def i11(c):
    c.add_expense(640, day="2026-09-30")
    bad = c.db.scalar(
        "SELECT COUNT(*) FROM transactions WHERE occurred_on NOT GLOB "
        "'[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'")
    return _ok(bad == 0, f"non-ISO dates stored: {bad}")


def i12(c):
    other = c.svc.register_family("Other Family", "Other Admin", "other@test.kz", "Passw0rd1")
    other_cats = {x["name"]: x for x in c.svc.list_categories(other["family_id"])}
    c.svc.add_transaction(other, "expense", 999999, other_cats["Food"]["id"], "2026-10-12")
    s = c.svc.month_summary(c.family, 2026, 10)
    ok = s["expense_cents"] == 250000
    return _ok(ok, f"first family expense={s['expense_cents']} cents (other family wrote 999999.00)")


def i13(c):
    user = c.svc.authenticate("admin@test.kz", "Passw0rd1")
    stored = c.db.query_one("SELECT password_hash FROM users WHERE email = 'admin@test.kz'")["password_hash"]
    ok = "password_hash" not in user and stored.startswith("pbkdf2_sha256$") and "Passw0rd1" not in stored
    return _ok(ok, f"keys={sorted(user)[:5]}..., hash prefix={stored[:14]}")


def i14(c):
    member = c.svc.join_family(
        c.svc.get_family(c.family)["invite_code"], "Second Member", "member@test.kz", "Passw0rd1")
    c.svc.set_member_active(c.admin, member["id"], False)
    ok, msg = _rejected(lambda: c.svc.add_transaction(member, "expense", 100, c.cats["Food"]["id"], "2026-10-12"))
    left = c.db.scalar("SELECT COUNT(*) FROM transactions WHERE user_id = ?", (member["id"],))
    return _ok(ok and left == 0, f"{msg}, rows written by the deactivated member={left}")


# ------------------------------------------------------------------------ UAT
def _ui():
    path = os.path.join(OUT, "team_ui_results.json")
    if not os.path.exists(path):
        return None
    return {r["name"]: r for r in json.load(open(path, encoding="utf-8"))}


def _ui_case(names):
    data = _ui()
    if data is None:
        return "NORUN", "UI run not executed"
    missing = [n for n in names if n not in data]
    if missing:
        return "NORUN", f"checks not found: {missing}"
    ok = all(data[n]["ok"] for n in names)
    details = "; ".join(f"{n}: {'PASS' if data[n]['ok'] else 'FAIL'}" for n in names)
    return ("PASS" if ok else "FAIL"), details


def f16(c):
    """The build now shows a human-readable transaction ID (Task 7: generated automatically)."""
    for _ in range(5):
        c.add_expense(100, day="2026-10-21")
    rows = [r for r in c.svc.list_transactions(c.family) if r["occurred_on"].isoformat() == "2026-10-21"]
    codes = [r.get("code") for r in rows]
    ok = len(rows) == 5 and all(codes) and len(set(codes)) == 5
    pattern_ok = all(str(x).startswith("TX-") and str(x)[3:].isdigit() and len(str(x)) == 9 for x in codes)
    return _ok(ok and pattern_ok, f"codes={codes[:3]}... unique={len(set(codes))}, format TX-000123")


def u01(c):
    return _ui_case(["Admin signs in (arman@family.kz / Demo1234)",
                     "Dashboard shows the balance computed by the database"])


def u02(c):
    return _ui_case(["A negative amount is refused with a readable rule message"])


def u03(c):
    return _ui_case(["Expense saves without an exception",
                     "The form wrote exactly one row to the database",
                     "The new expense appears in the history table",
                     "Dashboard balance dropped by exactly the new expense"])


def u04(c):
    return _ui_case(["A member sees the budget page read-only"])


def u05(c):
    member = c.svc.join_family(
        c.svc.get_family(c.family)["invite_code"], "Second Member", "member@test.kz", "Passw0rd1")
    txn = c.add_expense(700, day="2026-10-19")
    ok, msg = _rejected(lambda: c.svc.delete_transaction(member, txn))
    still = c.db.scalar("SELECT COUNT(*) FROM transactions WHERE id = ?", (txn,))
    return _ok(ok and still == 1, f"{msg}, row still present={still}")


def u06(c):
    return _ui_case(["Wrong password is refused with a message"])


CASES = [
    dict(id="TC-T-01", suite="Functional", prio="High", fn=f01,
         scenario="Add a valid expense (Food, 2 500.00, 2026-10-12) through the team service",
         expected="Record saved, October expense = 5 000.00"),
    dict(id="TC-T-02", suite="Functional", prio="High", fn=f02,
         scenario="Save an expense with an empty amount", expected="Rejected: amount is required"),
    dict(id="TC-T-03", suite="Functional", prio="Critical", fn=f03,
         scenario="Save an expense with a negative amount (-500.00)", expected="Rejected by the rule"),
    dict(id="TC-T-04", suite="Functional", prio="High", fn=f04,
         scenario="Save an expense with amount = 0", expected="Rejected: greater than zero"),
    dict(id="TC-T-05", suite="Functional", prio="Medium", fn=f05,
         scenario="Save an expense with a non-numeric amount ('two thousand')", expected="Rejected with a readable message"),
    dict(id="TC-T-06", suite="Functional", prio="High", fn=f06,
         scenario="Save an expense dated in the future", expected="Rejected: date cannot be in the future"),
    dict(id="TC-T-07", suite="Functional", prio="High", fn=f07,
         scenario="Save an expense with a non-ISO date (10/10/2026)", expected="Rejected: use YYYY-MM-DD"),
    dict(id="TC-T-08", suite="Functional", prio="High", fn=f08,
         scenario="Save an expense with an archived (unapproved) category", expected="Rejected: choose from the family list"),
    dict(id="TC-T-09", suite="Functional", prio="High", fn=f09,
         scenario="Save an expense with a category id that does not exist", expected="Rejected, nothing stored"),
    dict(id="TC-T-10", suite="Functional", prio="High", fn=f10,
         scenario="Save 12 345.67 and read the stored value", expected="Stored as exactly 1 234 567 cents"),
    dict(id="TC-T-11", suite="Functional", prio="High", fn=f11,
         scenario="Add freelance income (30 000.00) and read the month", expected="October income = 360 000.00"),
    dict(id="TC-T-12", suite="Functional", prio="High", fn=f12,
         scenario="Open the October summary", expected="Balance = income − expense = 327 500.00"),
    dict(id="TC-T-13", suite="Functional", prio="Medium", fn=f13,
         scenario="Open the category breakdown", expected="Category totals equal income + expense, all named"),
    dict(id="TC-T-14", suite="Functional", prio="High", fn=f14,
         scenario="Save three expenses of 0.10 and read the total", expected="Total is exactly 250 030 cents"),
    dict(id="TC-T-15", suite="Functional", prio="High", fn=f15,
         scenario="Attempt an invalid save and count the rows", expected="No row written"),

    dict(id="TC-T-16", suite="Integration", prio="High", fn=i01,
         scenario="Save through the app, read the row with raw SQL", expected="Stored amount = 123 456 cents"),
    dict(id="TC-T-17", suite="Integration", prio="Critical", fn=i02,
         scenario="Write a negative amount directly to the database", expected="CHECK constraint rejects it"),
    dict(id="TC-T-18", suite="Integration", prio="Critical", fn=i03,
         scenario="Register a second account with an existing e-mail (different case)",
         expected="Rejected and still one user"),
    dict(id="TC-T-19", suite="Integration", prio="High", fn=i04,
         scenario="Insert a transaction with a non-existent category_id", expected="Foreign key rejects it"),
    dict(id="TC-T-20", suite="Integration", prio="High", fn=i05,
         scenario="Join transactions to categories after a rejected attempt", expected="No row without a category"),
    dict(id="TC-T-21", suite="Integration", prio="High", fn=i06,
         scenario="Compare the service summary with an independent SQL aggregate", expected="Identical totals"),
    dict(id="TC-T-22", suite="Integration", prio="High", fn=i07,
         scenario="Save, open a second connection to the same file, read the row", expected="Row survives the restart"),
    dict(id="TC-T-23", suite="Integration", prio="Medium", fn=i08,
         scenario="Save a September record and open both months", expected="Each month shows only its own expense"),
    dict(id="TC-T-24", suite="Integration", prio="Medium", fn=i09,
         scenario="Save a note with Cyrillic text and read it back", expected="Note stored unchanged"),
    dict(id="TC-T-25", suite="Integration", prio="High", fn=i10,
         scenario="Insert an orphan row inside a transaction, then roll back", expected="No orphan remains"),
    dict(id="TC-T-26", suite="Integration", prio="Medium", fn=i11,
         scenario="Store dates and check every stored value", expected="All dates are YYYY-MM-DD"),
    dict(id="TC-T-27", suite="Integration", prio="High", fn=i12,
         scenario="A second family writes an expense; read the first family's month",
         expected="Families are isolated: 2 500.00 only"),
    dict(id="TC-T-28", suite="Integration", prio="High", fn=i13,
         scenario="Read the signed-in user object and the stored password", expected="No hash leaves the service"),
    dict(id="TC-T-29", suite="Integration", prio="High", fn=i14,
         scenario="Deactivate a member, then write with their stale session object",
         expected="The write is refused (defence in depth)"),

    dict(id="TC-T-30", suite="UAT", prio="High", fn=u01,
         scenario="Admin signs in and reads the dashboard", expected="Five screens and the DB balance on screen"),
    dict(id="TC-T-31", suite="UAT", prio="Medium", fn=u02,
         scenario="Admin types a negative amount and reads the error", expected="Readable rule message, nothing saved"),
    dict(id="TC-T-32", suite="UAT", prio="High", fn=u03,
         scenario="Admin saves 12 000.00 and checks history and dashboard",
         expected="One new row, shown in history, balance drops"),
    dict(id="TC-T-33", suite="UAT", prio="Medium", fn=u04,
         scenario="Member opens the budget page", expected="Read-only, no admin buttons"),
    dict(id="TC-T-34", suite="UAT", prio="Critical", fn=u05,
         scenario="Member tries to delete the admin's expense", expected="Refused, row still exists"),
    dict(id="TC-T-35", suite="UAT", prio="High", fn=u06,
         scenario="Wrong password on the sign-in form", expected="Refused with a message"),

    # added after the v1.1 update introduced a readable transaction code
    dict(id="TC-T-36", suite="Functional", prio="High", fn=f16,
         scenario="Read the transaction codes of five new expenses",
         expected="Five unique codes in the format TX-000123, generated by the system"),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    results = []
    for case in CASES:
        ctx = None
        try:
            ctx = Ctx()
            status, actual = case["fn"](ctx)
        except Exception:
            status = "FAIL"
            actual = "error: " + traceback.format_exc(limit=2).strip().splitlines()[-1]
        finally:
            if ctx:
                ctx.close()
        results.append(dict(id=case["id"], suite=case["suite"], prio=case["prio"],
                            scenario=case["scenario"], expected=case["expected"],
                            status=status, actual=actual))
        print(f"{case['id']:<9}{case['suite']:<13}{status:<7}{case['scenario'][:62]}")

    summary = {"total": len(results), "pass": 0, "fail": 0, "norun": 0, "by_suite": {}}
    for r in results:
        bucket = summary["by_suite"].setdefault(r["suite"], {"total": 0, "pass": 0, "fail": 0})
        bucket["total"] += 1
        if r["status"] == "PASS":
            summary["pass"] += 1
            bucket["pass"] += 1
        elif r["status"] == "NORUN":
            summary["norun"] += 1
        else:
            summary["fail"] += 1
            bucket["fail"] += 1
    summary["pass_rate"] = round(100 * summary["pass"] / summary["total"], 1)

    label = os.environ.get("FBT_LABEL", "team v1.8 (23.11) — Family_Budget_Tracker_Arman")
    payload = {"build": label, "app_dir": APP,
               "results": results, "summary": summary, "today": TODAY.isoformat()}
    with open(os.path.join(OUT, "team_results.json"), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)

    print()
    for suite, v in summary["by_suite"].items():
        print(f"  {suite:<12}{v['pass']}/{v['total']}")
    print(f"\nteam build: {summary['pass']}/{summary['total']} PASS ({summary['pass_rate']}%), "
          f"{summary['fail']} FAIL, {summary['norun']} not run")
    print("saved ->", os.path.join(OUT, "team_results.json"))


if __name__ == "__main__":
    main()
