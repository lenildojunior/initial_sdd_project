"""Read-only queries of the credits spent in the current month."""

import sqlite3

from credit_control import db


class Unavailable(Exception):
    """Spending could not be read."""


def user_spending(connection, company_id, user_id, today):
    rows = _query(
        connection,
        "SELECT COALESCE(SUM(spent_credit), 0) AS total_credits_usage FROM credits_usage"
        " WHERE user_id = ? AND company_id = ? AND created_at >= ? AND created_at < ?",
        (user_id, company_id, *db.month_limits_utc(today)),
    )
    return rows[0]["total_credits_usage"]


def read_client(company_id, today=None):
    """Return the spending of each user id found in a client's usage."""
    with db.read() as connection:
        rows = _query(
            connection,
            "SELECT user_id, SUM(spent_credit) AS spent FROM credits_usage"
            " WHERE company_id = ? AND created_at >= ? AND created_at < ?"
            " GROUP BY user_id ORDER BY user_id",
            (company_id, *db.month_limits_utc(today or db.today())),
        )
    return {row["user_id"]: row["spent"] for row in rows}


def read_unknown_clients(today=None):
    """Return the spending of each client id that matches no client."""
    with db.read() as connection:
        rows = _query(
            connection,
            "SELECT company_id, SUM(spent_credit) AS spent FROM credits_usage"
            " WHERE company_id NOT IN (SELECT id FROM clientes)"
            " AND created_at >= ? AND created_at < ?"
            " GROUP BY company_id ORDER BY company_id",
            db.month_limits_utc(today or db.today()),
        )
    return {row["company_id"]: row["spent"] for row in rows}


def _query(connection, query, values):
    try:
        return connection.execute(query, values).fetchall()
    except sqlite3.Error as error:
        raise Unavailable from error
