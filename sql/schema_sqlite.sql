-- Family Budget Tracker - SQLite schema (used for the offline demo and unit tests).
-- Mirrors sql/schema_postgres.sql. Money is stored as integer cents.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS families (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    invite_code TEXT    NOT NULL UNIQUE,
    currency    TEXT    NOT NULL DEFAULT 'KZT',
    created_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    family_id     INTEGER NOT NULL REFERENCES families (id) ON DELETE CASCADE,
    full_name     TEXT    NOT NULL,
    email         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    role          TEXT    NOT NULL DEFAULT 'member'
                          CHECK (role IN ('admin', 'member')),
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS categories (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    family_id           INTEGER NOT NULL REFERENCES families (id) ON DELETE CASCADE,
    name                TEXT    NOT NULL,
    kind                TEXT    NOT NULL CHECK (kind IN ('expense', 'income')),
    monthly_limit_cents INTEGER CHECK (monthly_limit_cents IS NULL OR monthly_limit_cents > 0),
    is_active           INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    UNIQUE (family_id, name, kind)
);

CREATE TABLE IF NOT EXISTS transactions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    family_id    INTEGER NOT NULL REFERENCES families (id) ON DELETE CASCADE,
    user_id      INTEGER NOT NULL REFERENCES users (id),
    category_id  INTEGER NOT NULL REFERENCES categories (id),
    kind         TEXT    NOT NULL CHECK (kind IN ('expense', 'income')),
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    occurred_on  TEXT    NOT NULL,
    note         TEXT    NOT NULL DEFAULT '',
    created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Same receipt table as in schema_postgres.sql (Alibek's design).
CREATE TABLE IF NOT EXISTS receipts (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id INTEGER NOT NULL REFERENCES transactions (id) ON DELETE CASCADE,
    family_id      INTEGER NOT NULL REFERENCES families (id) ON DELETE CASCADE,
    uploaded_by    INTEGER NOT NULL REFERENCES users (id),
    original_name  TEXT    NOT NULL,
    stored_name    TEXT    NOT NULL UNIQUE,
    content_type   TEXT    NOT NULL CHECK (content_type IN ('image/jpeg', 'image/png', 'application/pdf')),
    file_size      INTEGER NOT NULL CHECK (file_size > 0 AND file_size <= 10485760),
    created_at     TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Every change made by a family member: who did what, when, to which record.
CREATE TABLE IF NOT EXISTS audit_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    family_id  INTEGER NOT NULL REFERENCES families (id) ON DELETE CASCADE,
    user_id    INTEGER REFERENCES users (id) ON DELETE SET NULL,
    action     TEXT    NOT NULL,
    entity     TEXT    NOT NULL,
    entity_id  INTEGER,
    details    TEXT    NOT NULL DEFAULT '',
    created_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_transactions_family_date
    ON transactions (family_id, occurred_on DESC);

CREATE INDEX IF NOT EXISTS ix_transactions_category
    ON transactions (category_id);

CREATE INDEX IF NOT EXISTS ix_users_family
    ON users (family_id);

CREATE INDEX IF NOT EXISTS ix_receipts_transaction
    ON receipts (transaction_id);

CREATE INDEX IF NOT EXISTS ix_audit_family_date
    ON audit_log (family_id, created_at DESC);

-- Same compatibility view as in schema_postgres.sql.
CREATE VIEW IF NOT EXISTS user_balance AS
SELECT
    u.id AS user_id,
    u.full_name,
    ROUND(COALESCE(SUM(CASE WHEN t.kind = 'income' THEN t.amount_cents ELSE 0 END), 0) / 100.0, 2) AS total_income,
    ROUND(COALESCE(SUM(CASE WHEN t.kind = 'expense' THEN t.amount_cents ELSE 0 END), 0) / 100.0, 2) AS total_expenses,
    ROUND(COALESCE(SUM(CASE WHEN t.kind = 'income' THEN t.amount_cents ELSE -t.amount_cents END), 0) / 100.0, 2) AS balance
FROM users u
LEFT JOIN transactions t ON t.user_id = u.id
GROUP BY u.id, u.full_name;


CREATE VIEW IF NOT EXISTS transactions_kzt AS
SELECT
    t.id,
    t.family_id,
    t.user_id,
    t.category_id,
    t.kind,
    ROUND(t.amount_cents / 100.0, 2) AS amount_kzt,
    t.occurred_on,
    t.note,
    t.created_at
FROM transactions t;
