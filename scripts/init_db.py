"""Create the database with test data. Run with: python -m scripts.init_db [--reset]"""

import argparse
import secrets
import sqlite3
import sys
from pathlib import Path

from credit_control import auth, db

SCHEMA = Path(__file__).with_name("schema.sql")
ADMIN_LOGIN = "admin"
ADMIN_ID = 1


def insert_test_data(connection, admin_password):
    today = db.today()
    this_month = db.first_day(today)
    last_month = db.add_months(today, -1)
    unused_password = auth.hash_password(secrets.token_urlsafe())

    connection.executemany(
        "INSERT INTO clientes (id, nome_cliente) VALUES (?, ?)",
        [(1, "Alfa"), (2, "Beta"), (3, "Gama")],
    )
    connection.execute(
        "INSERT INTO usuarios (id, login, name, password, is_admin) VALUES (?, ?, ?, ?, 1)",
        (ADMIN_ID, ADMIN_LOGIN, "Admin", auth.hash_password(admin_password)),
    )
    connection.executemany(
        "INSERT INTO usuarios (id, company_id, login, name, password) VALUES (?, ?, ?, ?, ?)",
        [
            (id_, company_id, name.lower(), name, unused_password)
            for id_, company_id, name in [
                (2, 1, "Ana"),
                (3, 1, "Bruno"),
                (4, 1, "Carla"),
                (5, 2, "Davi"),
                (6, 2, "Elisa"),
                (7, 3, "Fabio"),
            ]
        ],
    )

    # company, user, type, credits, first month, number of months
    contracts = [
        (1, None, "BASE_QUOTA", 100, this_month, 12),
        (1, 2, "BASE_QUOTA", 50, this_month, 12),
        (1, 3, "BASE_QUOTA", 40, this_month, 12),
        (2, None, "BASE_QUOTA", 100, last_month, 2),
        (2, None, "ADDON_CREDIT", 30, last_month, 1),
        (2, 5, "BASE_QUOTA", 70, last_month, 12),
        (2, 6, "BASE_QUOTA", 60, last_month, 12),
    ]
    connection.executemany(
        "INSERT INTO credit_contracts"
        " (company_id, user_id, type, credits, start_date, end_date, created_by)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        [
            (
                company_id,
                user_id,
                type_,
                credits,
                start.isoformat(),
                db.last_day(db.add_months(start, months - 1)).isoformat(),
                ADMIN_ID,
            )
            for company_id, user_id, type_, credits, start, months in contracts
        ],
    )

    now = db.utc_now()
    during_last_month = f"{last_month.isoformat()} 12:00:00"
    connection.executemany(
        "INSERT INTO credits_usage (company_id, user_id, spent_credit, created_at)"
        " VALUES (?, ?, ?, ?)",
        [
            (1, 2, 20, now),
            (1, 2, 15, during_last_month),
            (1, 3, 40, now),
            (2, 5, 10, now),
            (2, 6, 5, now),
            (3, 7, 5, now),
            (3, 999, 3, now),
        ],
    )


def main():
    parser = argparse.ArgumentParser(description="Create the database with test data.")
    parser.add_argument(
        "--reset", action="store_true", help="erase the current database file first"
    )
    args = parser.parse_args()

    path = Path(db.DB_PATH)
    if path.exists():
        if not args.reset:
            sys.exit(f"{path} already exists. Use --reset to erase it and start again.")
        path.unlink()
    path.parent.mkdir(parents=True, exist_ok=True)

    admin_password = secrets.token_urlsafe(12)
    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(SCHEMA.read_text())
        with connection:
            insert_test_data(connection, admin_password)
    finally:
        connection.close()

    print(f"Database created at {path}")
    print(f"Login: {ADMIN_LOGIN}")
    print(f"Password (shown only now): {admin_password}")


if __name__ == "__main__":
    main()
