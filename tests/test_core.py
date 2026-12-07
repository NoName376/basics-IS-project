"""Unit tests for the application core (no browser and no server required).

Run:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import os
import shutil
import sys
import unittest
import uuid
from unittest import mock
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

TMP_ROOT = Path(__file__).resolve().parent / "_tmp"

from core.db import Database
from core.export import transactions_to_csv
from core.i18n import (
    CATEGORY_NAMES,
    LANGUAGES,
    TRANSLATIONS,
    category_label,
    missing_keys,
    month_label,
    placeholder_mismatches,
    t,
)
from core.insights import build_insights
from core.presentation import budget_rows_html, trend_html
from core.report import monthly_report_csv
from core.security import hash_password, is_valid_email, normalize_email, verify_password
from core.services import AccessDenied, AuthError, BudgetService, ConflictError, NotFound
from core.validators import ValidationError, format_money, month_bounds, parse_amount, parse_date


class BaseCase(unittest.TestCase):
    def setUp(self) -> None:
        TMP_ROOT.mkdir(parents=True, exist_ok=True)
        self.tmp = TMP_ROOT / f"case_{uuid.uuid4().hex[:10]}"
        self.tmp.mkdir(parents=True)
        self.db = Database(None, self.tmp / "test.db")
        self.db.init_schema()
        self.svc = BudgetService(self.db, "KZT")
        self.admin = self.svc.register_family("Test Family", "Arman Admin", "arman@test.kz", "Secret123")
        self.cats = {c["name"]: c for c in self.svc.list_categories(self.admin["family_id"])}

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def add(self, name: str, amount: float, day: date | None = None, kind: str = "expense", user=None):
        user = user or self.admin
        return self.svc.add_transaction(user, kind, amount, self.cats[name]["id"], day or date.today())


class TestSecurity(unittest.TestCase):
    def test_hash_is_salted_and_verifiable(self):
        first = hash_password("Secret123")
        second = hash_password("Secret123")
        self.assertNotEqual(first, second, "each password must get its own salt")
        self.assertTrue(verify_password("Secret123", first))
        self.assertFalse(verify_password("secret123", first))
        self.assertNotIn("Secret123", first)

    def test_bad_hash_is_rejected_without_crashing(self):
        self.assertFalse(verify_password("anything", "garbage"))
        self.assertFalse(verify_password("anything", ""))

    def test_email_normalisation(self):
        self.assertEqual(normalize_email("  Arman@Test.KZ "), "arman@test.kz")
        self.assertTrue(is_valid_email("arman@test.kz"))
        self.assertFalse(is_valid_email("arman@test"))
        self.assertFalse(is_valid_email("arman test@kz"))


class TestValidators(unittest.TestCase):
    def test_amount_accepts_real_input(self):
        self.assertEqual(parse_amount("2500"), 250_000)
        self.assertEqual(parse_amount("2500.5"), 250_050)
        self.assertEqual(parse_amount("2 500,75"), 250_075)
        self.assertEqual(parse_amount(45.1), 4_510)

    def test_amount_rejects_invalid_values(self):
        for bad in ["", "-500", "0", "abc", "12.345", "1e5", None]:
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                parse_amount(bad)

    def test_date_rules(self):
        today = date(2026, 11, 2)
        self.assertEqual(parse_date("2026-10-10", today=today), date(2026, 10, 10))
        with self.assertRaises(ValidationError):
            parse_date("2027-01-15", today=today)  # future
        with self.assertRaises(ValidationError):
            parse_date("10.10.2026", today=today)  # wrong format

    def test_money_format(self):
        self.assertEqual(format_money(250_000), "2 500.00 KZT")
        self.assertEqual(format_money(-50), "-0.50 KZT")
        self.assertEqual(format_money(None), "—")


class TestRegistration(BaseCase):
    def test_registration_creates_admin_and_defaults(self):
        user = self.svc.get_user(self.admin["id"])
        self.assertEqual(user["role"], "admin")
        self.assertNotIn("password_hash", user)
        self.assertGreaterEqual(len(self.cats), 8)
        self.assertEqual(self.cats["Food"]["monthly_limit_cents"], 150_000 * 100)

    def test_duplicate_email_is_rejected(self):
        with self.assertRaises(ConflictError):
            self.svc.register_family("Other", "Someone", "arman@test.kz", "Secret123")

    def test_weak_password_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.svc.register_family("Other", "Someone", "new@test.kz", "short")

    def test_join_with_invite_code(self):
        family = self.svc.get_family(self.admin["family_id"])
        member = self.svc.join_family(family["invite_code"], "Aigerim", "aigerim@test.kz", "Secret123")
        self.assertEqual(member["role"], "member")
        self.assertEqual(member["family_id"], self.admin["family_id"])

    def test_join_with_wrong_code(self):
        with self.assertRaises(ValidationError):
            self.svc.join_family("XXXXXX", "Nobody", "nobody@test.kz", "Secret123")

    def test_authenticate(self):
        self.assertEqual(self.svc.authenticate("ARMAN@test.kz ", "Secret123")["id"], self.admin["id"])
        with self.assertRaises(AuthError):
            self.svc.authenticate("arman@test.kz", "wrong-pass1")


class TestTransactions(BaseCase):
    def test_add_expense_changes_balance(self):
        self.add("Food", 2500)
        self.add("Transport", 800)
        summary = self.svc.month_summary(self.admin["family_id"], date.today().year, date.today().month)
        self.assertEqual(summary["expense_cents"], 330_000)
        self.assertEqual(summary["balance_cents"], -330_000)
        self.assertEqual(summary["transaction_count"], 2)

    def test_income_increases_balance(self):
        self.add("Salary", 600_000, kind="income")
        self.assertEqual(self.svc.lifetime_balance(self.admin["family_id"])["balance_cents"], 60_000_000)

    def test_negative_and_future_rejected(self):
        with self.assertRaises(ValidationError):
            self.add("Food", -500)
        with self.assertRaises(ValidationError):
            self.add("Food", 1000, date.today() + timedelta(days=1))

    def test_category_type_must_match(self):
        with self.assertRaises(ValidationError):
            self.add("Salary", 1000, kind="expense")  # Salary is an income category

    def test_category_from_other_family_is_rejected(self):
        stranger = self.svc.register_family("Other Family", "Stranger", "s@test.kz", "Secret123")
        other_food = next(c for c in self.svc.list_categories(stranger["family_id"]) if c["name"] == "Food")
        with self.assertRaises(ValidationError):
            self.svc.add_transaction(self.admin, "expense", 1000, other_food["id"], date.today())

    def test_member_cannot_delete_someone_elses_row(self):
        admin_tx = self.add("Food", 1000)
        family = self.svc.get_family(self.admin["family_id"])
        member = self.svc.join_family(family["invite_code"], "Aigerim", "aigerim@test.kz", "Secret123")
        with self.assertRaises(AccessDenied):
            self.svc.delete_transaction(member, admin_tx)
        self.svc.delete_transaction(self.admin, admin_tx)
        self.assertEqual(self.svc.list_transactions(self.admin["family_id"]), [])

    def test_member_cannot_create_categories(self):
        family = self.svc.get_family(self.admin["family_id"])
        member = self.svc.join_family(family["invite_code"], "Aigerim", "aigerim@test.kz", "Secret123")
        with self.assertRaises(AccessDenied):
            self.svc.create_category(member, "Pets", "expense", 10_000)

    def test_search_and_filters(self):
        self.add("Food", 1000)
        self.add("Transport", 500)
        rows = self.svc.list_transactions(self.admin["family_id"], search="food")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["category"], "Food")


class TestBudgets(BaseCase):
    def test_budget_thresholds(self):
        self.add("Food", 100_000)  # limit 150 000 -> 66% ok
        row = next(r for r in self.svc.budget_status(self.admin["family_id"], date.today().year,
                                                     date.today().month) if r["name"] == "Food")
        self.assertEqual(row["status"], "ok")

        self.add("Food", 25_000)  # 125 000 -> 83% warning
        row = next(r for r in self.svc.budget_status(self.admin["family_id"], date.today().year,
                                                     date.today().month) if r["name"] == "Food")
        self.assertEqual(row["status"], "warning")
        self.assertAlmostEqual(row["percent"], 83.33, places=1)

        self.add("Food", 30_000)  # 155 000 -> over
        row = next(r for r in self.svc.budget_status(self.admin["family_id"], date.today().year,
                                                     date.today().month) if r["name"] == "Food")
        self.assertEqual(row["status"], "over")
        self.assertEqual(row["remaining_cents"], -5_000_00)

    def test_trend_has_requested_months(self):
        self.add("Food", 1000)
        trend = self.svc.monthly_trend(self.admin["family_id"], 6)
        self.assertEqual(len(trend), 6)
        self.assertEqual(trend[-1]["expense_cents"], 100_000)

    def test_month_bounds(self):
        start, end = month_bounds(2026, 2)
        self.assertEqual(start, date(2026, 2, 1))
        self.assertEqual(end, date(2026, 2, 28))


class TestAdminActions(BaseCase):
    def test_role_change_and_last_admin_protection(self):
        family = self.svc.get_family(self.admin["family_id"])
        member = self.svc.join_family(family["invite_code"], "Aigerim", "aigerim@test.kz", "Secret123")
        self.svc.set_member_role(self.admin, member["id"], "admin")
        self.assertEqual(self.svc.get_user(member["id"])["role"], "admin")

        with self.assertRaises(AccessDenied):
            self.svc.set_member_role(self.admin, self.admin["id"], "member")
        with self.assertRaises(AccessDenied):
            self.svc.set_member_active(self.admin, self.admin["id"], False)

    def test_deactivated_member_cannot_write_with_a_stale_object(self):
        """TC-T-29 from Abu's suite: the service must re-read is_active, not trust the caller."""
        family = self.svc.get_family(self.admin["family_id"])
        member = self.svc.join_family(family["invite_code"], "Aigerim", "aigerim@test.kz", "Secret123")
        self.svc.set_member_active(self.admin, member["id"], False)
        # `member` still says is_active = 1; only the database knows the truth.
        self.assertEqual(int(member["is_active"]), 1)
        with self.assertRaises(AccessDenied):
            self.svc.add_transaction(member, "expense", 100, self.cats["Food"]["id"], date.today())
        self.assertEqual(self.svc.list_transactions(self.admin["family_id"]), [])

    def test_set_limit_and_archive(self):
        self.svc.set_category_limit(self.admin, self.cats["Food"]["id"], 200_000)
        food = next(c for c in self.svc.list_categories(self.admin["family_id"]) if c["name"] == "Food")
        self.assertEqual(food["monthly_limit_cents"], 20_000_000)
        self.svc.archive_category(self.admin, self.cats["Food"]["id"])
        self.assertNotIn("Food", [c["name"] for c in self.svc.list_categories(self.admin["family_id"])])


class TestPresentation(unittest.TestCase):
    def test_budget_bar_escapes_user_input(self):
        rows = [
            {
                "name": "<script>alert(1)</script>",
                "limit_cents": 100_000,
                "spent_cents": 50_000,
                "remaining_cents": 50_000,
                "percent": 50.0,
                "status": "ok",
            }
        ]
        markup = budget_rows_html(rows)
        self.assertNotIn("<script>", markup)
        self.assertIn("&lt;script&gt;", markup)
        self.assertIn("width:50.0%", markup)
        self.assertIn("fill-ok", markup)

    def test_budget_bar_over_limit(self):
        rows = [
            {
                "name": "Food",
                "limit_cents": 100_000,
                "spent_cents": 120_000,
                "remaining_cents": -20_000,
                "percent": 120.0,
                "status": "over",
            }
        ]
        markup = budget_rows_html(rows)
        self.assertIn("fill-over", markup)
        self.assertIn("width:100.0%", markup)
        self.assertIn("Over by 200.00 KZT", markup)

    def test_budget_bar_without_limit(self):
        rows = [
            {
                "name": "Other",
                "limit_cents": None,
                "spent_cents": 5_000,
                "remaining_cents": None,
                "percent": None,
                "status": "no_limit",
            }
        ]
        markup = budget_rows_html(rows)
        self.assertIn("No monthly limit set", markup)
        self.assertIn("width:0.0%", markup)

    def test_trend_without_data_does_not_crash(self):
        markup = trend_html([])
        self.assertIn("trend-plot", markup)

    def test_trend_scales_to_the_peak(self):
        trend = [
            {"label": "Oct 2026", "short_label": "Oct", "income_cents": 600_000, "expense_cents": 300_000},
            {"label": "Nov 2026", "short_label": "Nov", "income_cents": 300_000, "expense_cents": 150_000},
        ]
        markup = trend_html(trend)
        self.assertIn("height:100.0%", markup)
        self.assertIn("height:50.0%", markup)


class TestExport(unittest.TestCase):
    def test_csv_has_header_and_rows(self):
        rows = [
            {
                "code": "TX-000001",
                "occurred_on": date(2026, 10, 10),
                "kind": "expense",
                "category": "Food",
                "member": "Arman",
                "amount_cents": 250_050,
                "note": "Магнум",
            }
        ]
        payload = transactions_to_csv(rows)
        text = payload.decode("utf-8-sig")
        lines = text.strip().splitlines()
        self.assertEqual(lines[0], "Transaction ID,Date,Type,Category,Member,Amount,Note")
        self.assertEqual(len(lines), 2)
        self.assertIn("TX-000001,2026-10-10,expense,Food,Arman,2500.50", lines[1])
        self.assertIn("Магнум", lines[1])

    def test_csv_of_empty_selection(self):
        text = transactions_to_csv([]).decode("utf-8-sig").strip().splitlines()
        self.assertEqual(len(text), 1)


class TestReceipts(BaseCase):
    def test_attach_receipt_and_flag(self):
        tx = self.add("Food", 1000)
        receipt_id = self.svc.add_receipt(self.admin, tx, "receipt.jpg", "data/receipts/a.jpg", "image/jpeg", 1024)
        self.assertGreater(receipt_id, 0)
        rows = self.svc.list_transactions(self.admin["family_id"])
        self.assertTrue(rows[0]["has_receipt"])
        stored = self.svc.receipts_for(self.admin["family_id"], tx)
        self.assertEqual(stored[0]["content_type"], "image/jpeg")
        self.assertEqual(int(stored[0]["file_size"]), 1024)
        self.assertEqual(stored[0]["original_name"], "receipt.jpg")

    def test_without_receipt_the_flag_is_false(self):
        self.add("Food", 1000)
        rows = self.svc.list_transactions(self.admin["family_id"])
        self.assertFalse(rows[0]["has_receipt"])
        self.assertEqual(self.svc.receipts_for(self.admin["family_id"], rows[0]["id"]), [])

    def test_pdf_receipt_is_accepted(self):
        tx = self.add("Food", 1000)
        receipt_id = self.svc.add_receipt(self.admin, tx, "scan.pdf", "data/receipts/a.pdf", "application/pdf", 4096)
        self.assertGreater(receipt_id, 0)
        stored = self.svc.receipts_for(self.admin["family_id"], tx)
        self.assertEqual(stored[0]["content_type"], "application/pdf")

    def test_wrong_file_type_is_rejected(self):
        tx = self.add("Food", 1000)
        with self.assertRaises(ValidationError):
            self.svc.add_receipt(self.admin, tx, "scan.txt", "data/receipts/a.txt", "text/plain", 1024)

    def test_oversized_file_is_rejected(self):
        tx = self.add("Food", 1000)
        with self.assertRaises(ValidationError):
            self.svc.add_receipt(self.admin, tx, "big.jpg", "data/receipts/a.jpg", "image/jpeg", 11 * 1024 * 1024)

    def test_receipt_for_another_family_is_rejected(self):
        other = self.svc.register_family("Other Family", "Stranger", "stranger@test.kz", "Secret123")
        other_cats = {c["name"]: c for c in self.svc.list_categories(other["family_id"])}
        foreign_tx = self.svc.add_transaction(
            other, "expense", 100, other_cats["Food"]["id"], date.today()
        )
        with self.assertRaises(NotFound):
            self.svc.add_receipt(self.admin, foreign_tx, "receipt.jpg", "data/receipts/a.jpg", "image/jpeg", 1024)

    def test_deleting_a_transaction_deletes_its_receipt(self):
        tx = self.add("Food", 1000)
        self.svc.add_receipt(self.admin, tx, "receipt.jpg", "data/receipts/a.jpg", "image/jpeg", 1024)
        self.svc.delete_transaction(self.admin, tx)
        self.assertEqual(self.svc.receipts_for(self.admin["family_id"], tx), [])


class TestReport(BaseCase):
    def test_monthly_report_contains_totals_and_budgets(self):
        self.add("Food", 2500)
        month = self.svc.month_summary(self.admin["family_id"], date.today().year, date.today().month)
        budgets = self.svc.budget_status(self.admin["family_id"], date.today().year, date.today().month)
        text = monthly_report_csv(month, budgets, "KZT").decode("utf-8-sig")
        self.assertIn("Family Budget Tracker", text)
        self.assertIn(month["label"], text)
        self.assertIn("2500.00", text)
        self.assertIn("Food", text)
        self.assertIn("within limit", text)

    def test_report_marks_an_over_budget_category(self):
        self.add("Food", 160_000)  # limit is 150 000
        month = self.svc.month_summary(self.admin["family_id"], date.today().year, date.today().month)
        budgets = self.svc.budget_status(self.admin["family_id"], date.today().year, date.today().month)
        text = monthly_report_csv(month, budgets, "KZT").decode("utf-8-sig")
        self.assertIn("over limit", text)


class TestReceiptAccess(BaseCase):
    """F-4 and F-5: the rules that came with Alibek's receipt module."""

    def setUp(self):
        super().setUp()
        family = self.svc.get_family(self.admin["family_id"])
        self.member = self.svc.join_family(family["invite_code"], "Member", "member@test.kz", "Secret123")

    def _expense(self, actor=None):
        actor = actor or self.admin
        return self.svc.add_transaction(actor, "expense", 1000, self.cats["Food"]["id"], date.today())

    def test_receipt_on_income_is_rejected(self):
        income = self.svc.add_transaction(
            self.admin, "income", 1000, self.cats["Salary"]["id"], date.today()
        )
        with self.assertRaises(ValidationError) as ctx:
            self.svc.add_receipt(self.admin, income, "r.jpg", "data/receipts/r.jpg", "image/jpeg", 1024)
        self.assertIn("expense", ctx.exception.message.lower())
        self.assertEqual(self.svc.receipts_for(self.admin["family_id"], income), [])

    def test_member_cannot_attach_to_foreign_expense(self):
        admin_expense = self._expense()
        with self.assertRaises(ValidationError) as ctx:
            self.svc.add_receipt(
                self.member, admin_expense, "r.jpg", "data/receipts/r.jpg", "image/jpeg", 1024
            )
        self.assertIn("own expense", ctx.exception.message.lower())
        self.assertEqual(self.svc.receipts_for(self.admin["family_id"], admin_expense), [])

    def test_member_can_attach_to_own_expense(self):
        own = self._expense(self.member)
        receipt_id = self.svc.add_receipt(
            self.member, own, "r.jpg", "data/receipts/r.jpg", "image/jpeg", 1024
        )
        self.assertGreater(receipt_id, 0)

    def test_admin_can_attach_to_member_expense(self):
        member_expense = self._expense(self.member)
        receipt_id = self.svc.add_receipt(
            self.admin, member_expense, "r.jpg", "data/receipts/r.jpg", "image/jpeg", 1024
        )
        self.assertGreater(receipt_id, 0)

    def test_check_receipt_target_allows_pre_validation(self):
        expense = self._expense()
        row = self.svc.check_receipt_target(self.admin, expense)
        self.assertEqual(row["kind"], "expense")


class TestI18n(unittest.TestCase):
    def test_every_key_has_all_three_languages(self):
        for language in LANGUAGES:
            self.assertEqual(missing_keys(language), [], f"{language} misses keys")

    def test_translation_and_fallback(self):
        self.assertEqual(t("dash.income", "ru"), "Доходы")
        self.assertEqual(t("dash.income", "kk"), "Кірістер")
        self.assertEqual(t("dash.income", "en"), "Income")
        self.assertEqual(t("unknown.key", "ru"), "unknown.key")

    def test_month_names_are_localised(self):
        self.assertEqual(month_label(2026, 1, "en"), "January 2026")
        self.assertEqual(month_label(2026, 11, "ru"), "Ноябрь 2026")
        self.assertEqual(month_label(2026, 3, "kk"), "Наурыз 2026")
        self.assertEqual(month_label(2026, 12, "xx"), "December 2026")

    def test_placeholders_are_substituted(self):
        text = t("insight.mom_up", "ru", percent=12, prev="10.2026", diff="1 000.00 KZT")
        self.assertIn("12", text)
        self.assertIn("10.2026", text)
        self.assertIn("1 000.00", text)

    def test_same_placeholders_in_all_languages(self):
        params = {"percent": 1, "prev": "x", "diff": "y"}
        for language in LANGUAGES:
            t("insight.mom_up", language, **params)  # must not raise


    def test_placeholders_match_across_languages(self):
        """A translation that loses {amount} would print a sentence without the number."""
        self.assertEqual(placeholder_mismatches(), {})

    def test_placeholder_mismatch_is_detected(self):
        import core.i18n as i18n

        key = "insight.mom_up"
        original = i18n.TRANSLATIONS[key]["kk"]
        i18n.TRANSLATIONS[key]["kk"] = "Шығыстар жоғары"
        try:
            self.assertIn(key, i18n.placeholder_mismatches())
        finally:
            i18n.TRANSLATIONS[key]["kk"] = original


class TestCategoryLabels(unittest.TestCase):
    def test_default_categories_are_translated(self):
        self.assertEqual(category_label("Food", "kk"), "Азық-түлік")
        self.assertEqual(category_label("Food", "ru"), "Еда")
        self.assertEqual(category_label("Food", "en"), "Food")

    def test_unknown_or_renamed_category_stays_as_typed(self):
        self.assertEqual(category_label("Питомцы", "kk"), "Питомцы")
        self.assertEqual(category_label("My category", "ru"), "My category")

    def test_every_default_category_has_both_languages(self):
        for name, entry in CATEGORY_NAMES.items():
            self.assertTrue(entry.get("ru"), name)
            self.assertTrue(entry.get("kk"), name)


class TestInsights(BaseCase):
    def test_rich_month_gives_several_insights(self):
        self.add("Salary", 300_000, kind="income")
        self.add("Food", 10_000)
        self.add("Food", 12_000)
        self.add("Food", 11_000)
        self.add("Food", 90_000)  # far above the median -> unusual
        self.add("Transport", 5_000)
        today = date.today()
        # A fixed day keeps the forecast branch stable: on the 25th the pace is
        # calm, on the 1st the same spending projects far above the limits.
        insights = build_insights(
            self.svc, self.admin["family_id"], today.year, today.month,
            today=date(today.year, today.month, 25),
        )
        keys = {item["key"] for item in insights}
        self.assertIn("insight.top_category", keys)
        self.assertIn("insight.unusual", keys)
        self.assertIn("insight.forecast_ok", keys)

    def test_empty_month_explains_itself(self):
        insights = build_insights(self.svc, self.admin["family_id"], 2020, 1)
        self.assertEqual(insights[0]["key"], "insight.no_data")

    def test_insight_text_renders_in_every_language(self):
        self.add("Salary", 100_000, kind="income")
        self.add("Food", 40_000)
        insights = build_insights(self.svc, self.admin["family_id"], date.today().year, date.today().month)
        for item in insights:
            for language in LANGUAGES:
                text = t(item["key"], language, **item["params"])
                self.assertNotIn("{", text)


class TestConfig(unittest.TestCase):
    def test_force_sqlite_overrides_the_url_file(self):
        import core.config as config

        old_file = config.URL_FILE
        config.URL_FILE = TMP_ROOT / "postgres_url_force.txt"
        try:
            config.URL_FILE.write_text("postgresql://from-file", encoding="utf-8")
            with mock.patch.dict(os.environ, {"FBT_FORCE_SQLITE": "1"}):
                self.assertIsNone(config.load_settings().database_url)
            os.environ.pop("FBT_FORCE_SQLITE", None)
            self.assertEqual(config.load_settings().database_url, "postgresql://from-file")
        finally:
            config.URL_FILE = old_file
            os.environ.pop("FBT_FORCE_SQLITE", None)


    def test_connection_is_read_from_env_first(self):
        import core.config as config

        old_file = config.URL_FILE
        config.URL_FILE = TMP_ROOT / "postgres_url.txt"
        try:
            config.URL_FILE.write_text("postgresql://from-file", encoding="utf-8")
            with mock.patch.dict(os.environ, {"DATABASE_URL": "postgresql://from-env"}):
                self.assertEqual(config.load_settings().database_url, "postgresql://from-env")
            os.environ.pop("DATABASE_URL", None)
            self.assertEqual(config.load_settings().database_url, "postgresql://from-file")
        finally:
            config.URL_FILE = old_file
            os.environ.pop("DATABASE_URL", None)


class TestAudit(BaseCase):
    def member_user(self) -> dict:
        family = self.svc.get_family(self.admin["family_id"])
        return self.svc.join_family(
            family["invite_code"], "Test Member", f"member_{uuid.uuid4().hex[:6]}@test.kz", "Secret123"
        )

    def test_writes_are_recorded_with_the_author(self):
        transaction_id = self.add("Food", 10_000)
        actions = {row["action"] for row in self.svc.list_audit(self.admin)}
        self.assertIn("transaction.create", actions)
        created = next(row for row in self.svc.list_audit(self.admin) if row["action"] == "transaction.create")
        self.assertEqual(created["entity_id"], transaction_id)
        self.assertEqual(created["member"], self.admin["full_name"])
        self.assertIn("10000.00", created["details"])

    def test_delete_reports_the_removed_row(self):
        transaction_id = self.add("Food", 7_500)
        self.svc.delete_transaction(self.admin, transaction_id)
        deleted = next(row for row in self.svc.list_audit(self.admin) if row["action"] == "transaction.delete")
        self.assertEqual(deleted["entity_id"], transaction_id)
        self.assertIn("7500.00", deleted["details"])

    def test_limit_change_keeps_before_and_after(self):
        category = next(c for c in self.svc.list_categories(self.admin["family_id"]) if c["kind"] == "expense")
        self.svc.set_category_limit(self.admin, category["id"], 50_000)
        row = next(r for r in self.svc.list_audit(self.admin) if r["action"] == "category.limit")
        self.assertIn("-> 5000000", row["details"])

    def test_member_cannot_read_the_log(self):
        with self.assertRaises(AccessDenied):
            self.svc.list_audit(self.member_user())

    def test_filters_by_action_and_member(self):
        self.add("Food", 1_000)
        rows = self.svc.list_audit(self.admin, action="transaction.create")
        self.assertTrue(rows)
        self.assertTrue(all(row["action"] == "transaction.create" for row in rows))
        mine = self.svc.list_audit(self.admin, member_id=self.admin["id"])
        self.assertTrue(all(row["member"] == self.admin["full_name"] for row in mine))
        self.assertEqual(self.svc.list_audit(self.admin, member_id=self.member_user()["id"]), [])


class TestSearch(BaseCase):
    def test_one_query_returns_three_kinds_of_records(self):
        self.svc.add_transaction(
            self.admin, "expense", 5_000, self.cats["Food"]["id"], date.today(), "Magnum weekly groceries"
        )
        found = self.svc.search_all(self.admin, "food")
        self.assertTrue(found["transactions"], "category name must match a transaction")
        self.assertTrue(found["categories"], "category itself must be found")
        self.assertEqual(found["categories"][0]["name"], "Food")

    def test_finds_a_transaction_by_its_note(self):
        self.svc.add_transaction(
            self.admin, "expense", 2_000, self.cats["Food"]["id"], date.today(), "coffee with Aigerim"
        )
        found = self.svc.search_all(self.admin, "coffee")
        self.assertEqual(len(found["transactions"]), 1)
        self.assertIn("coffee", found["transactions"][0]["note"])

    def test_finds_a_member_by_name_and_email(self):
        by_name = self.svc.search_all(self.admin, "arman")
        self.assertTrue(by_name["members"])
        by_email = self.svc.search_all(self.admin, "arman@test.kz")
        self.assertTrue(by_email["members"])

    def test_short_query_returns_nothing(self):
        found = self.svc.search_all(self.admin, "f")
        self.assertEqual(found, {"transactions": [], "categories": [], "members": []})

    def test_another_family_is_not_visible(self):
        other = self.svc.register_family("Other Family", "Zhanel Other", "zhanel@other.kz", "Secret123")
        found = self.svc.search_all(other, "arman")
        self.assertFalse(found["members"], "a stranger must not find our members")
        self.assertFalse(found["transactions"])


class TestDuplicateGuard(BaseCase):
    def test_second_identical_expense_is_refused(self):
        self.add("Food", 5_000)
        with self.assertRaises(ValidationError) as caught:
            self.add("Food", 5_000)
        self.assertEqual(caught.exception.field, "duplicate")
        rows = [row for row in self.svc.list_transactions(self.admin["family_id"]) if row["amount_cents"] == 500_000]
        self.assertEqual(len(rows), 1, "only one row must exist after the refused save")

    def test_allow_duplicate_saves_the_second_purchase(self):
        self.add("Food", 5_000)
        transaction_id = self.svc.add_transaction(
            self.admin, "expense", 5_000, self.cats["Food"]["id"], date.today(), "", allow_duplicate=True
        )
        self.assertIsInstance(transaction_id, int)
        rows = [row for row in self.svc.list_transactions(self.admin["family_id"]) if row["amount_cents"] == 500_000]
        self.assertEqual(len(rows), 2)

    def test_different_amount_on_the_same_day_is_not_a_duplicate(self):
        self.add("Food", 5_000)
        self.add("Food", 5_100)  # must not raise
        rows = self.svc.list_transactions(self.admin["family_id"])
        self.assertEqual(len(rows), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
