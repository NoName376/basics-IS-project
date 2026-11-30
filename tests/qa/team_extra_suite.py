"""Extra cases for the features added on 16.11: receipts and the monthly CSV report.

The 36 acceptance cases stay as the regression baseline; these cover what is new
this week, against the same service layer the screens call.
"""
import csv
import io
import json
import os
import sys
import uuid
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.environ.get("FBT_APP")
                       or os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "results")
sys.path.insert(0, APP)

from core.db import Database  # noqa: E402
from core.i18n import LANGUAGES, TRANSLATIONS, missing_keys, month_label, t  # noqa: E402
try:  # optional: without the extended catalogue the language cases are skipped
    from core.i18n_ui import MESSAGE_KEYS, translate_message  # noqa: E402
    HAS_I18N_EXTRA = True
except ImportError:  # pragma: no cover - depends on the build
    MESSAGE_KEYS, translate_message = [], None
    HAS_I18N_EXTRA = False
from core.report import monthly_report_csv  # noqa: E402
from core.services import AppError, BudgetService  # noqa: E402
from core.validators import ValidationError  # noqa: E402

TODAY = date.today()


class Ctx:
    def __init__(self):
        base = os.path.join(OUT, "tmp")
        os.makedirs(base, exist_ok=True)
        self.tmp = os.path.join(base, "x_" + uuid.uuid4().hex[:10])
        os.makedirs(self.tmp, exist_ok=True)
        self.db = Database(sqlite_path=os.path.join(self.tmp, "t.db"))
        self.db.init_schema()
        self.svc = BudgetService(self.db)
        self.admin = self.svc.register_family("Extra Family", "Admin", "admin@extra.kz", "Passw0rd1")
        self.family = self.admin["family_id"]
        self.cats = {c["name"]: c for c in self.svc.list_categories(self.family)}
        self.expense_id = self.svc.add_transaction(
            self.admin, "expense", 2500, self.cats["Food"]["id"], "2026-11-10", "groceries")
        self.income_id = self.svc.add_transaction(
            self.admin, "income", 30000, self.cats["Salary"]["id"], "2026-11-10", "salary")

    def add_receipt(self, transaction_id, actor=None, name="receipt.pdf",
                    content_type="application/pdf", size=1024):
        return self.svc.add_receipt(actor or self.admin, transaction_id, name,
                                    "data/receipts/%s.pdf" % uuid.uuid4().hex, content_type, size)


def _rejected(fn):
    try:
        fn()
        return False, "no error raised"
    except (ValidationError, AppError) as exc:
        return True, f"{type(exc).__name__}: {getattr(exc, 'message', str(exc))}"
    except Exception as exc:  # noqa: BLE001
        return False, f"unexpected {type(exc).__name__}: {exc}"


def r01(c):
    rid = c.add_receipt(c.expense_id)
    row = c.db.query_one("SELECT * FROM receipts WHERE id = ?", (rid,))
    rows = c.svc.receipts_for(c.family, c.expense_id)
    ok = row and row["content_type"] == "application/pdf" and row["file_size"] == 1024 and len(rows) == 1
    return ("PASS" if ok else "FAIL"), f"receipt_id={rid}, rows={len(rows)}, meta={dict(row) if row else None}"


def r02(c):
    ok, msg = _rejected(lambda: c.add_receipt(c.expense_id, content_type="text/plain", name="a.txt"))
    return ("PASS" if ok else "FAIL"), msg


def r03(c):
    ok, msg = _rejected(lambda: c.add_receipt(c.expense_id, size=0))
    return ("PASS" if ok else "FAIL"), msg


def r04(c):
    ok, msg = _rejected(lambda: c.add_receipt(c.expense_id, size=10 * 1024 * 1024 + 1))
    return ("PASS" if ok else "FAIL"), msg


def r05(c):
    ok, msg = _rejected(lambda: c.add_receipt(c.expense_id, name="x" * 300 + ".pdf"))
    return ("PASS" if ok else "FAIL"), msg


def r06(c):
    """Alibek's spec: a receipt belongs to an expense, not to income."""
    ok, msg = _rejected(lambda: c.add_receipt(c.income_id))
    return ("PASS" if ok else "FAIL"), msg


def r07(c):
    """Alibek's spec: a member may attach only to their own expense."""
    member = c.svc.join_family(c.svc.get_family(c.family)["invite_code"], "Member", "m@extra.kz", "Passw0rd1")
    ok, msg = _rejected(lambda: c.add_receipt(c.expense_id, actor=member))
    return ("PASS" if ok else "FAIL"), msg


def r08(c):
    other = c.svc.register_family("Other", "Other Admin", "o@extra.kz", "Passw0rd1")
    ok, msg = _rejected(lambda: c.add_receipt(c.expense_id, actor=other))
    return ("PASS" if ok else "FAIL"), msg


def r09(c):
    c.add_receipt(c.expense_id)
    rows = c.svc.list_transactions(c.family, start=date(2026, 11, 10), end=date(2026, 11, 10), kind="expense")
    flag = rows[0].get("has_receipt") if rows else None
    return ("PASS" if flag in (1, True) else "FAIL"), f"has_receipt={flag}"


def p01(c):
    summary = c.svc.month_summary(c.family, 2026, 11)
    data = monthly_report_csv(summary, c.svc.budget_status(c.family, 2026, 11))
    text = data.decode("utf-8-sig")
    ok = data.startswith(b"\xef\xbb\xbf") and text.splitlines()[0].startswith("Family Budget Tracker")
    return ("PASS" if ok else "FAIL"), f"bom={data[:3]!r}, first_line={text.splitlines()[0]!r}"


def p02(c):
    summary = c.svc.month_summary(c.family, 2026, 11)
    data = monthly_report_csv(summary, c.svc.budget_status(c.family, 2026, 11)).decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(data)))
    values = {r[0]: r[1] for r in rows if len(r) >= 2}
    ok = (values.get("Income, KZT") == f"{summary['income_cents'] / 100:.2f}"
          and values.get("Expenses, KZT") == f"{summary['expense_cents'] / 100:.2f}"
          and values.get("Balance, KZT") == f"{summary['balance_cents'] / 100:.2f}")
    return ("PASS" if ok else "FAIL"), f"csv={values.get('Income, KZT')}/{values.get('Expenses, KZT')}, " \
                                       f"summary={summary['income_cents'] / 100}/{summary['expense_cents'] / 100}"


def p03(c):
    budgets = c.svc.budget_status(c.family, 2026, 11)
    data = monthly_report_csv(c.svc.month_summary(c.family, 2026, 11), budgets).decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(data)))
    header = next((r for r in rows if r and r[0] == "Category"), None)
    categories = [r[0] for r in rows if len(r) == 6 and r[0] not in ("Category",) and r[0]]
    ok = header is not None and len(categories) >= len([b for b in budgets if b["limit_cents"] is not None])
    return ("PASS" if ok else "FAIL"), f"header={header}, rows={len(categories)}"


def l01(c):
    """Every key must exist in English, Russian and Kazakh."""
    gaps = {lang: missing_keys(lang) for lang in LANGUAGES}
    ok = all(not v for v in gaps.values())
    return ("PASS" if ok else "FAIL"), f"languages={list(LANGUAGES)}, missing={ {k: len(v) for k, v in gaps.items()} }"


def l02(c):
    """Placeholders like {amount} must match across languages, or a sentence breaks."""
    import re
    bad = []
    for key, entry in TRANSLATIONS.items():
        sets = {lang: frozenset(re.findall(r"\{(\w+)\}", entry.get(lang, ""))) for lang in ("en", "ru", "kk")}
        if len(set(sets.values())) > 1:
            bad.append(key)
    return ("PASS" if not bad else "FAIL"), f"keys with mismatched placeholders: {len(bad)} {bad[:3]}"


def l03(c):
    """Unknown language or unknown key falls back, never crashes a screen."""
    english = t("nav.history", "de")
    unknown = t("no.such.key", "ru")
    ok = english == "History" and unknown == "no.such.key"
    return ("PASS" if ok else "FAIL"), f"fallback en={english!r}, unknown key={unknown!r}"


def l04(c):
    """Switching the interface language must not change a single stored number."""
    before = c.svc.month_summary(c.family, 2026, 11)
    ru_label = t("nav.history", "ru")
    kk_label = t("nav.history", "kk")
    after = c.svc.month_summary(c.family, 2026, 11)
    ok = before == after and ru_label != kk_label and before["expense_cents"] == 250000
    return ("PASS" if ok else "FAIL"), f"summary unchanged, ru={ru_label!r}, kk={kk_label!r}, expense={after['expense_cents']}"


def l05(c):
    """Kazakh letters must survive the CSV report (UTF-8 with BOM)."""
    cat_id = c.svc.create_category(c.admin, "Дәмхана", "expense")
    c.svc.add_transaction(c.admin, "expense", 1500, cat_id, "2026-11-12", "Кафе, Алматы")
    summary = c.svc.month_summary(c.family, 2026, 11)
    data = monthly_report_csv(summary, c.svc.budget_status(c.family, 2026, 11))
    text = data.decode("utf-8-sig")
    ok = data.startswith(b"\xef\xbb\xbf") and "Дәмхана" in text and "ә" in text
    return ("PASS" if ok else "FAIL"), f"bom={data[:3]!r}, has_category={'Дәмхана' in text}"


def l06(c):
    """Category names are user data: a language switch renames the interface, not the data."""
    before = [row["name"] for row in c.svc.list_categories(c.family)]
    ru_nav = t("nav.categories", "ru")
    kk_nav = t("nav.categories", "kk")
    after = [row["name"] for row in c.svc.list_categories(c.family)]
    ok = before == after and "Food" in before and ru_nav != "Categories & budgets" and kk_nav != ru_nav
    return ("PASS" if ok else "FAIL"), f"{len(before)} categories unchanged, ru={ru_nav!r}, kk={kk_nav!r}"


def l07(c):
    """Every service message must have a Russian and a Kazakh translation."""
    import re as _re
    untranslated, wrong = [], []
    for message in (m for m in MESSAGE_KEYS if len(m.split()) >= 2):
        ru = translate_message(message, "ru", t)
        kk = translate_message(message, "kk", t)
        if ru == message or kk == message:
            untranslated.append(message)
        elif not _re.search(r"[А-Яа-яӘәҒғҚқҢңӨөҰұҮүҺһІі]", ru) or not _re.search(r"[А-Яа-яӘәҒғҚқҢңӨөҰұҮүҺһІі]", kk):
            wrong.append(message)
    ok = not untranslated and not wrong
    return ("PASS" if ok else "FAIL"), f"messages={len(MESSAGE_KEYS)}, untranslated={len(untranslated)}, " \
                                       f"wrong_script={len(wrong)} {untranslated[:2]}"


def l08(c):
    """A message built from data keeps the data after translation."""
    message = 'Category "Питомцы" already exists.'
    ru = translate_message(message, "ru", t)
    kk = translate_message(message, "kk", t)
    ok = "Питомцы" in ru and "Питомцы" in kk and ru != message and kk != message
    return ("PASS" if ok else "FAIL"), f"ru={ru!r}, kk={kk!r}"


def l09(c):
    """The monthly report is translated, and the numbers stay the same."""
    summary = c.svc.month_summary(c.family, 2026, 11)
    budgets = c.svc.budget_status(c.family, 2026, 11)
    lines = {}
    for language in ("en", "ru", "kk"):
        text = monthly_report_csv(summary, budgets, "KZT", language).decode("utf-8-sig")
        lines[language] = text.splitlines()
    header_en, header_ru, header_kk = lines["en"][0], lines["ru"][0], lines["kk"][0]
    amount_rows = [",".join(row.split(",")[1:]) for row in (lines["en"][2], lines["ru"][2], lines["kk"][2])]
    ok = (len({header_en, header_ru, header_kk}) == 3
          and len(set(amount_rows)) == 1
          and "Семейный бюджет" in header_ru and "Отбасылық" in header_kk)
    return ("PASS" if ok else "FAIL"), f"headers differ, income line stable={len(set(amount_rows)) == 1}"


def l10(c):
    """Members, roles, statuses and buttons are translated (they were English in the screenshot)."""
    keys = ["table.name", "table.email", "table.role", "table.status", "table.active",
            "role.admin", "role.member", "mem.deactivate", "mem.reactivate", "mem.manage",
            "hist.download_csv", "hist.delete_txn", "hist.receipt_col", "hist.all",
            "cat.add_title", "cat.archive_title"]
    bad = []
    for key in keys:
        en, ru, kk = (t(key, lang) for lang in ("en", "ru", "kk"))
        if ru == en or kk == en or not ru or not kk:
            bad.append(key)
    return ("PASS" if not bad else "FAIL"), f"checked {len(keys)} labels, untranslated={bad[:4]}"


def l11(c):
    """Month names are localised everywhere: picker, dashboard heading, report."""
    ru = month_label(2026, 11, "ru")
    kk = month_label(2026, 11, "kk")
    en = month_label(2026, 11, "en")
    short_kk = month_label(2026, 11, "kk", short=True)
    summary = c.svc.month_summary(c.family, 2026, 11)
    data = monthly_report_csv(summary, c.svc.budget_status(c.family, 2026, 11), "KZT", "ru")
    ok = (ru == "Ноябрь 2026" and kk == "Қараша 2026" and en == "November 2026"
          and short_kk == "қар" and "Ноябрь" in data.decode("utf-8-sig"))
    return ("PASS" if ok else "FAIL"), f"ru={ru!r}, kk={kk!r}, short_kk={short_kk!r}"


def d01(c):
    """New feature: the same expense cannot be saved twice by accident."""
    first = c.svc.add_transaction(c.admin, "expense", 4300, c.cats["Food"]["id"], "2026-11-20", "second purchase")
    ok, msg = _rejected(lambda: c.svc.add_transaction(c.admin, "expense", 4300, c.cats["Food"]["id"], "2026-11-20", "second purchase"))
    rows = c.db.scalar("SELECT COUNT(*) FROM transactions WHERE amount_cents = 430000")
    return ("PASS" if ok and rows == 1 and first else "FAIL"), f"{msg}, rows_with_4300={rows}"


def d02(c):
    """A real second purchase can still be saved explicitly."""
    c.svc.add_transaction(c.admin, "expense", 4300, c.cats["Food"]["id"], "2026-11-20", "second purchase")
    second = c.svc.add_transaction(c.admin, "expense", 4300, c.cats["Food"]["id"], "2026-11-20",
                                   "", allow_duplicate=True)
    rows = c.db.scalar("SELECT COUNT(*) FROM transactions WHERE amount_cents = 430000")
    return ("PASS" if second and rows == 2 else "FAIL"), f"rows_with_4300={rows}"


def d03(c):
    """A different amount on the same day is not treated as a duplicate."""
    c.svc.add_transaction(c.admin, "expense", 4300, c.cats["Food"]["id"], "2026-11-20", "second purchase")
    other = c.svc.add_transaction(c.admin, "expense", 4400, c.cats["Food"]["id"], "2026-11-20", "another purchase")
    rows = c.db.scalar("SELECT COUNT(*) FROM transactions WHERE occurred_on = '2026-11-20'")
    return ("PASS" if other and rows == 2 else "FAIL"), f"rows_on_day={rows} (2 new rows, no duplicate block)"


CASES = [
    dict(id="TC-X-01", suite="Receipts", prio="High", fn=r01,
         scenario="Attach a PDF receipt to an expense",
         expected="One receipts row with type, size and a link to the transaction"),
    dict(id="TC-X-02", suite="Receipts", prio="High", fn=r02,
         scenario="Attach a text file as a receipt", expected="Rejected: only JPEG/PNG/PDF"),
    dict(id="TC-X-03", suite="Receipts", prio="Medium", fn=r03,
         scenario="Attach an empty file", expected="Rejected: the file is empty"),
    dict(id="TC-X-04", suite="Receipts", prio="High", fn=r04,
         scenario="Attach a file larger than 10 MB", expected="Rejected: 10 MB limit"),
    dict(id="TC-X-05", suite="Receipts", prio="Low", fn=r05,
         scenario="Attach a file with a 300-character name", expected="Rejected: file name too long"),
    dict(id="TC-X-06", suite="Receipts", prio="High", fn=r06,
         scenario="Attach a receipt to an income row", expected="Rejected: receipts belong to expenses"),
    dict(id="TC-X-07", suite="Receipts", prio="Critical", fn=r07,
         scenario="Member attaches a receipt to another member's expense",
         expected="Rejected: only the owner or an admin"),
    dict(id="TC-X-08", suite="Receipts", prio="Critical", fn=r08,
         scenario="Attach a receipt to a transaction of another family",
         expected="Rejected: transaction not in your family"),
    dict(id="TC-X-09", suite="Receipts", prio="Medium", fn=r09,
         scenario="Read the history after attaching a receipt", expected="The row is marked as having a receipt"),
    dict(id="TC-X-10", suite="Report", prio="High", fn=p01,
         scenario="Download the monthly CSV report", expected="UTF-8 BOM and a report title on the first line"),
    dict(id="TC-X-11", suite="Report", prio="High", fn=p02,
         scenario="Compare the CSV totals with the month summary",
         expected="Income, expense and balance match the summary"),
    dict(id="TC-X-12", suite="Report", prio="Medium", fn=p03,
         scenario="Check the category block of the report", expected="A category row for every expense budget"),

    dict(id="TC-X-13", suite="Locale", prio="High", fn=l01,
         scenario="Check the translation dictionary for ru and kk",
         expected="No missing keys in any of the three languages"),
    dict(id="TC-X-14", suite="Locale", prio="High", fn=l02,
         scenario="Compare placeholders across the three languages",
         expected="Every key uses the same {placeholders} in en, ru and kk"),
    dict(id="TC-X-15", suite="Locale", prio="Medium", fn=l03,
         scenario="Request an unknown language and an unknown key",
         expected="Falls back to English and to the key, no exception"),
    dict(id="TC-X-16", suite="Locale", prio="Critical", fn=l04,
         scenario="Switch the interface language and re-read the month",
         expected="The stored numbers are identical, only the labels change"),
    dict(id="TC-X-17", suite="Locale", prio="High", fn=l05,
         scenario="Write a Kazakh category and export the CSV report",
         expected="UTF-8 BOM and the Kazakh letters survive the round trip"),
    dict(id="TC-X-18", suite="Locale", prio="Critical", fn=l06,
         scenario="Switch language and read the category list",
         expected="Interface labels change, category names stay as the family wrote them"),
    dict(id="TC-X-19", suite="Locale", prio="High", fn=l07,
         scenario="Translate every message raised by the service layer",
         expected="Every message has ru and kk text in the right alphabet"),
    dict(id="TC-X-20", suite="Locale", prio="High", fn=l08,
         scenario='Translate a message with data: Category "Питомцы" already exists.',
         expected="The category name survives translation"),
    dict(id="TC-X-21", suite="Locale", prio="High", fn=l09,
         scenario="Export the monthly report in en, ru and kk",
         expected="Headers are translated, the numbers are identical"),
    dict(id="TC-X-22", suite="Locale", prio="High", fn=l10,
         scenario="Check the labels from the screenshot: members, roles, buttons, receipt column",
         expected="All 16 labels have Russian and Kazakh text"),
    dict(id="TC-X-23", suite="Locale", prio="High", fn=l11,
         scenario="Read month names in the picker, the heading and the report",
         expected="Ноябрь 2026 / Қараша 2026 and the Kazakh short form"),

    dict(id="TC-X-24", suite="Feature", prio="Critical", fn=d01,
         scenario="Save the same expense twice by accident",
         expected="The second save is refused as a duplicate, one row in the database"),
    dict(id="TC-X-25", suite="Feature", prio="High", fn=d02,
         scenario="Confirm that a real second purchase may be saved",
         expected="allow_duplicate=True saves the row"),
    dict(id="TC-X-26", suite="Feature", prio="Medium", fn=d03,
         scenario="Save a different amount on the same day",
         expected="Not treated as a duplicate"),
]


import inspect  # noqa: E402

LOCALE_IDS = {f"TC-X-{n}" for n in range(13, 24)}
GUARD_IDS = {"TC-X-24", "TC-X-25", "TC-X-26"}


def _has_guard(ctx):
    return "allow_duplicate" in inspect.signature(ctx.svc.add_transaction).parameters


def _skip_reason(case_id, ctx):
    """Say honestly what this build cannot run yet."""
    if case_id in LOCALE_IDS and not HAS_I18N_EXTRA:
        return "core/i18n_ui.py is not in this build yet"
    if case_id in GUARD_IDS and not _has_guard(ctx):
        return "duplicate guard is not merged into this build yet"
    return None


def main():
    os.makedirs(OUT, exist_ok=True)
    results = []
    for case in CASES:
        ctx = None
        try:
            ctx = Ctx()
            reason = _skip_reason(case["id"], ctx)
            if reason:
                status, actual = "SKIP", reason
            else:
                status, actual = case["fn"](ctx)
        except Exception as exc:  # noqa: BLE001
            status, actual = "FAIL", f"error: {type(exc).__name__}: {exc}"
        results.append(dict(id=case["id"], suite=case["suite"], prio=case["prio"], scenario=case["scenario"],
                            expected=case["expected"], status=status, actual=actual))
        print(f"{case['id']:<9}{case['suite']:<10}{status:<7}{case['scenario'][:58]}")

    summary = {"total": len(results), "pass": sum(1 for r in results if r["status"] == "PASS"),
               "fail": sum(1 for r in results if r["status"] == "FAIL"),
               "skip": sum(1 for r in results if r["status"] == "SKIP")}
    summary["pass_rate"] = round(100 * summary["pass"] / summary["total"], 1)
    payload = {"build": "team v1.8 (23.11) — receipts, report, ru/kk", "app_dir": APP,
               "results": results, "summary": summary, "today": TODAY.isoformat()}
    with open(os.path.join(OUT, "extra_results.json"), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(f"\nnew features: {summary['pass']}/{summary['total']} PASS ({summary['pass_rate']}%)")
    print("saved ->", os.path.join(OUT, "extra_results.json"))


if __name__ == "__main__":
    main()
