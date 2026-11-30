"""Copy every record from one PostgreSQL database to another.

Typical use: move the team data from the Tokyo project to a new Supabase
project in Frankfurt.

    python tools/migrate_data.py ^
        --from "postgresql://...old..." ^
        --to   "postgresql://...new..."

What it does:
  1. copies families -> users -> categories -> transactions -> receipts,
     keeping the original ids so every foreign key stays valid;
  2. skips rows that already exist (safe to run twice);
  3. resets the identity sequences, so new records do not collide;
  4. compares row counts and the money total on both sides at the end.

The target must already have the schema: run sql/schema_postgres.sql there first.
Receipt files are not copied - only their database rows (paths stay the same).
"""

from __future__ import annotations

import argparse
import sys
from typing import Any

import psycopg2
import psycopg2.extras

# Order matters: parents before children.
TABLES: list[tuple[str, list[str]]] = [
    ("families", ["id", "name", "invite_code", "currency", "created_at"]),
    (
        "users",
        ["id", "family_id", "full_name", "email", "password_hash", "role", "is_active", "created_at"],
    ),
    ("categories", ["id", "family_id", "name", "kind", "monthly_limit_cents", "is_active"]),
    (
        "transactions",
        ["id", "family_id", "user_id", "category_id", "kind", "amount_cents", "occurred_on", "note", "created_at"],
    ),
    (
        "receipts",
        [
            "id",
            "transaction_id",
            "family_id",
            "uploaded_by",
            "original_name",
            "stored_name",
            "content_type",
            "file_size",
            "created_at",
        ],
    ),
]


def connect(dsn: str):
    conn = psycopg2.connect(dsn, connect_timeout=10)
    conn.cursor_factory = psycopg2.extras.RealDictCursor
    return conn


def fetch(conn, table: str, columns: list[str]) -> list[dict[str, Any]]:
    with conn.cursor() as cur:
        cur.execute(f"SELECT {', '.join(columns)} FROM {table} ORDER BY id")
        return [dict(row) for row in cur.fetchall()]


def insert_rows(conn, table: str, columns: list[str], rows: list[dict[str, Any]]) -> int:
    if not rows:
        return 0
    placeholders = ", ".join(["%s"] * len(columns))
    sql = (
        f"INSERT INTO {table} ({', '.join(columns)}) VALUES %s "
        f"ON CONFLICT (id) DO NOTHING"
    )
    values = [tuple(row[column] for column in columns) for row in rows]
    with conn.cursor() as cur:
        psycopg2.extras.execute_values(cur, sql, values, page_size=200)
        inserted = cur.rowcount
    conn.commit()
    return inserted


def reset_sequence(conn, table: str) -> None:
    """After inserting explicit ids the identity counter must catch up."""
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
            f"COALESCE((SELECT MAX(id) FROM {table}), 1))"
        )
    conn.commit()


def summary(conn) -> dict[str, Any]:
    result: dict[str, Any] = {}
    with conn.cursor() as cur:
        for table, _ in TABLES:
            cur.execute(f"SELECT COUNT(*) AS n FROM {table}")
            result[table] = int(cur.fetchone()["n"])
        cur.execute("SELECT COALESCE(SUM(amount_cents), 0) AS total FROM transactions")
        result["money_total_cents"] = int(cur.fetchone()["total"])
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Copy records between two PostgreSQL databases")
    parser.add_argument("--from", dest="source", required=True, help="source connection string")
    parser.add_argument("--to", dest="target", required=True, help="target connection string")
    parser.add_argument("--dry-run", action="store_true", help="only show what would be copied")
    parser.add_argument("--force", action="store_true", help="merge even if the target already has rows")
    args = parser.parse_args()

    print("Source:", args.source.split("@")[-1])
    print("Target:", args.target.split("@")[-1])

    source = connect(args.source)
    before = summary(source)
    print("\nSource rows:")
    for table, _ in TABLES:
        print(f"  {table:<14} {before[table]}")
    print(f"  money total    {before['money_total_cents'] / 100:.2f}")

    if args.dry_run:
        print("\nDry run: nothing was written.")
        return 0

    target = connect(args.target)
    after_schema = summary(target)
    if after_schema["families"] and not args.force:
        print("\nTarget already has data. Re-run with --force to merge anyway.")
        return 2

    print("\nCopying:")
    for table, columns in TABLES:
        rows = fetch(source, table, columns)
        inserted = insert_rows(target, table, columns, rows)
        reset_sequence(target, table)
        print(f"  {table:<14} {inserted} of {len(rows)} inserted")

    after = summary(target)
    print("\nVerification:")
    failures = 0
    for table, _ in TABLES:
        ok = before[table] == after[table]
        failures += 0 if ok else 1
        print(f"  {table:<14} source {before[table]:>4} | target {after[table]:>4} | {'OK' if ok else 'MISMATCH'}")
    money_ok = before["money_total_cents"] == after["money_total_cents"]
    failures += 0 if money_ok else 1
    print(
        f"  money total    source {before['money_total_cents'] / 100:.2f} | "
        f"target {after['money_total_cents'] / 100:.2f} | {'OK' if money_ok else 'MISMATCH'}"
    )

    source.close()
    target.close()
    if failures:
        print(f"\n{failures} check(s) failed - compare the tables before switching the application.")
        return 1
    print("\nAll records copied. Point postgres_url.txt at the new database.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
