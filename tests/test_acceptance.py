"""Acceptance tests for the Family Budget Tracker (Ali Akimbay, 24B031614).

These are the 12 test cases from docs/Test_Cases_Ali_Akimbay.docx.
Each test checks one acceptance criterion from my requirements:

    AC1  A user can create an account          TC-01, TC-02, TC-03
    AC2  A user can log in                     TC-04, TC-05
    AC3  A user can add income and expenses    TC-06 ... TC-10
    AC4  The system displays the correct balance   TC-11
    AC5  The system displays transaction history   TC-12

The tests call the same service functions that the screens use.
They run on a new empty SQLite database, so the demo data is not touched.

Run:
    python -m unittest tests.test_acceptance -v
"""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.db import Database
from core.services import AuthError, BudgetService, ConflictError
from core.validators import ValidationError

EMAIL = "ali@test.kz"
PASSWORD = "Demo1234"


class AcceptanceTests(unittest.TestCase):
    def setUp(self) -> None:
        # every test gets its own empty database
        self.tmp_dir = Path(tempfile.mkdtemp())
        db = Database(None, self.tmp_dir / "acceptance.db")
        db.init_schema()
        self.db = db
        self.svc = BudgetService(db, "KZT")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    # ---------------------------------------------------------------- helpers
    def register_ali(self) -> dict:
        return self.svc.register_family("Akimbay Family", "Ali Akimbay", EMAIL, PASSWORD)

    def category_id(self, user: dict, name: str) -> int:
        for cat in self.svc.list_categories(user["family_id"]):
            if cat["name"] == name:
                return cat["id"]
        raise AssertionError(f"category {name} not found")

    def count(self, table: str) -> int:
        return self.db.query_one(f"SELECT COUNT(*) AS n FROM {table}")["n"]

    # ---------------------------------------------------- AC1: create account
    def test_tc01_register_with_valid_data(self) -> None:
        user = self.register_ali()
        self.assertEqual(user["role"], "admin")
        self.assertEqual(len(self.svc.list_categories(user["family_id"])), 12)

    def test_tc02_register_with_weak_password(self) -> None:
        with self.assertRaises(ValidationError):
            self.svc.register_family("Test Family", "New User", "new@test.kz", "short")
        self.assertEqual(self.count("users"), 0)  # nothing was saved

    def test_tc03_register_with_existing_email(self) -> None:
        self.register_ali()
        with self.assertRaises(ConflictError) as ctx:
            self.svc.register_family("Other Family", "Someone", EMAIL, "Secret123")
        self.assertIn("already exists", str(ctx.exception))
        self.assertEqual(self.count("users"), 1)

    # ------------------------------------------------------------ AC2: log in
    def test_tc04_login_with_correct_password(self) -> None:
        self.register_ali()
        user = self.svc.authenticate(EMAIL, PASSWORD)
        self.assertEqual(user["full_name"], "Ali Akimbay")

    def test_tc05_login_with_wrong_password(self) -> None:
        self.register_ali()
        with self.assertRaises(AuthError) as ctx:
            self.svc.authenticate(EMAIL, "Wrong999")
        self.assertEqual(str(ctx.exception), "Wrong e-mail or password.")

    # ------------------------------------------- AC3: add income and expenses
    def test_tc06_add_expense(self) -> None:
        user = self.register_ali()
        food = self.category_id(user, "Food")
        self.svc.add_transaction(user, "expense", "12000", food, date.today())
        self.assertEqual(self.count("transactions"), 1)

    def test_tc07_add_income(self) -> None:
        user = self.register_ali()
        salary = self.category_id(user, "Salary")
        self.svc.add_transaction(user, "income", "300000", salary, date.today())
        self.assertEqual(self.count("transactions"), 1)

    def test_tc08_amount_zero_is_rejected(self) -> None:
        user = self.register_ali()
        food = self.category_id(user, "Food")
        with self.assertRaises(ValidationError):
            self.svc.add_transaction(user, "expense", "0", food, date.today())
        self.assertEqual(self.count("transactions"), 0)

    def test_tc09_expense_in_income_category_is_rejected(self) -> None:
        user = self.register_ali()
        salary = self.category_id(user, "Salary")
        with self.assertRaises(ValidationError):
            self.svc.add_transaction(user, "expense", "5000", salary, date.today())
        self.assertEqual(self.count("transactions"), 0)

    def test_tc10_future_date_is_rejected(self) -> None:
        user = self.register_ali()
        transport = self.category_id(user, "Transport")
        tomorrow = date.today() + timedelta(days=1)
        with self.assertRaises(ValidationError):
            self.svc.add_transaction(user, "expense", "2000", transport, tomorrow)
        self.assertEqual(self.count("transactions"), 0)

    # ------------------------------------------------------- AC4: balance
    def test_tc11_balance_after_income_and_expense(self) -> None:
        user = self.register_ali()
        self.svc.add_transaction(user, "expense", "12000", self.category_id(user, "Food"), date.today())
        self.svc.add_transaction(user, "income", "300000", self.category_id(user, "Salary"), date.today())
        balance = self.svc.lifetime_balance(user["family_id"])
        self.assertEqual(balance["balance_cents"], 288_000 * 100)  # 300 000 - 12 000

    # ------------------------------------------------------- AC5: history
    def test_tc12_history_shows_saved_records(self) -> None:
        user = self.register_ali()
        self.svc.add_transaction(user, "expense", "12000", self.category_id(user, "Food"), date.today())
        self.svc.add_transaction(user, "income", "300000", self.category_id(user, "Salary"), date.today())
        history = self.svc.list_transactions(user["family_id"])
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["kind"], "income")  # newest first
        self.assertEqual(history[0]["amount_cents"], 300_000 * 100)
        self.assertEqual(history[1]["amount_cents"], 12_000 * 100)
        self.assertEqual(history[1]["category"], "Food")
        self.assertEqual(history[1]["member"], "Ali Akimbay")


if __name__ == "__main__":
    unittest.main(verbosity=2)
