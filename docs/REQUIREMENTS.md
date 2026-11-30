# Requirements — Family Budget Tracker

Author: 24B031614 (System Analysis & Requirements), Team 38

## 1. Aim

Give a family one shared place to record income and expenses, so every member sees the same
balance, budgets and history at the same time.

## 2. Objectives

1. A family can create one shared workspace, and other members can join it with an invite code.
2. Every member can add income and expenses with a category, amount and date.
3. The system always shows the correct balance and the monthly summary.
4. The family admin can set monthly limits for expense categories and see when a limit is close.
5. Members can see, filter and search the transaction history and export it to CSV.
6. Wrong data (zero amount, future date, wrong category, weak password) is rejected with a clear message.

## 3. Actors

| Actor | Description |
|---|---|
| Guest | A person without an account. Can register a new family, join a family with an invite code, or log in. |
| Family member | Adds income and expenses, attaches receipts, views balance, history and statistics, searches, exports CSV, changes the language. |
| Admin | The person who created the family. Can do everything a Family member can, plus manage categories, budget limits and members, view the audit log and delete any transaction. |

Admin is connected to Family member with a generalization arrow (see the diagram below).

## 4. Use case diagram (version 3, three actors)

![Use case diagram](use_case_diagram.png)

## 5. Functional requirements

| ID | Requirement |
|---|---|
| FR-01 | The system shall let a user register a new family or join a family with an invite code, and log in with e-mail and password. |
| FR-02 | The system shall let a user add an income or an expense with type, amount, category, date and an optional note. |
| FR-03 | The system shall calculate and show the balance, the monthly summary and the status of category budgets. |
| FR-04 | The system shall show the transaction history with filters and search, newest first. |
| FR-05 | Only the admin shall manage categories, budget limits and members, and see the audit log. |
| FR-06 | The system shall show the interface in English, Russian or Kazakh, chosen by the user. |

## 6. Business rules

* Amount must be greater than zero.
* The date cannot be in the future.
* The category must match the type (an expense cannot go into an income category).
* E-mail must be unique. Password: at least 8 characters, with a letter and a digit.
* A member can delete only his own transactions. The admin can delete any.

## 7. Acceptance criteria

| Code | Criterion | Test cases |
|---|---|---|
| AC1 | A user can create an account | TC-01, TC-02, TC-03 |
| AC2 | A user can log in | TC-04, TC-05 |
| AC3 | A user can add income and expenses | TC-06 … TC-10 |
| AC4 | The system displays the correct balance | TC-11 |
| AC5 | The system displays transaction history | TC-12 |

The test cases are described in `Test_Cases_Ali_Akimbay.docx` and automated in
`tests/test_acceptance.py`:

```
python -m unittest tests.test_acceptance -v
```

Last run: 12 of 12 passed.
