# Analysis — Family Budget Tracker (Team 38)

## 1. Problem and users

In many families money is tracked in different places: one person keeps notes in a phone,
another remembers expenses, and nobody knows the real balance at the end of the month.
Our users are families (parents, adult children, people who live together) who want one shared
and simple record of income and expenses.

## 2. Aim

Build a web application where a family keeps one shared budget, so every member sees the same
balance, budgets and history at the same time.

## 3. Objectives

1. A family can create a shared workspace and members can join it with an invite code.
2. Every member can add income and expenses with category, amount and date; wrong data is rejected.
3. The system shows the correct balance, a monthly summary and the status of category budgets.
4. Members can see, filter and search the transaction history and export it to CSV.
5. The family admin can manage categories, budget limits and members, and see the audit log.
6. The interface works in three languages: English, Russian and Kazakh.

Details: [REQUIREMENTS.md](REQUIREMENTS.md).

## 4. Competitor analysis

| Competitor | What they do well | Weak points | How we are different |
|---|---|---|---|
| CoinKeeper | Category limits with overspending warnings; a family account where each member records expenses on his own device | Family accounting is a premium option (only with subscription); you cannot mark a transaction to a family member; you cannot limit a member's access to some accounts or categories | Free; every record shows which member added it; roles (admin / member) and an audit log of who changed what |
| Monefy | Very fast and simple adding of expenses, good charts | Mainly a personal app; sync between people goes through Dropbox / Google Drive and users complain it does not work well; no roles | Built for a family from the start: one shared database, everyone sees the same balance immediately, no third-party sync |
| Spendee | Nice charts, budgets with alerts, shared wallets, bank sync in Premium | Shared wallets need a paid plan (Plus or Premium); bank sync does not work with every bank | Shared budget for free, interface in Kazakh and Russian, prices in KZT, receipts can be attached to an expense |

Sources: CoinKeeper App Store page and help center, Monefy and "Our Expenses" App Store pages,
Spendee Premium page and App Store page (checked 30.11.2026).

## 5. SWOT

| Strengths | Weaknesses |
|---|---|
| One shared database, all members see the same numbers | Web only, no mobile app yet |
| Roles (admin / member), audit log, receipts | No bank synchronization, everything is entered by hand |
| Three languages (EN / RU / KZ) and KZT by default | No password reset by e-mail |
| Free and open source, runs on PostgreSQL or SQLite | Small team, limited time for testing on real users |

| Opportunities | Threats |
|---|---|
| Few family budget apps in Kazakh language | Big apps (CoinKeeper, Spendee) and bank apps already have budgeting |
| Families want to control spending when prices grow | Users may not trust a new app with financial data |
| Can add a mobile version, reminders and savings goals later | A data leak would destroy trust, so security must stay strong |

## 6. Diagrams

* Use case diagram (3 actors: Guest, Family member, Admin): [use_case_diagram.png](use_case_diagram.png)
* ER diagram (6 entities with primary and foreign keys): [er_diagram.png](er_diagram.png)
* Architecture: [architecture.png](architecture.png)
