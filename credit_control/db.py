"""SQLite connections and date helpers."""

import sqlite3
from contextlib import contextmanager
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "credits.db"
TIME_ZONE = ZoneInfo("America/Sao_Paulo")
LOCK_WAIT_SECONDS = 5
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


def _connect(mode):
    uri = f"{Path(DB_PATH).resolve().as_uri()}?mode={mode}"
    connection = sqlite3.connect(
        uri, uri=True, timeout=LOCK_WAIT_SECONDS, isolation_level=None
    )
    connection.row_factory = sqlite3.Row
    return connection


@contextmanager
def read():
    """Open a connection that cannot change the database."""
    connection = _connect("ro")
    try:
        yield connection
    finally:
        connection.close()


@contextmanager
def write():
    """Open a transaction that holds the write lock from its first read until it is saved."""
    connection = _connect("rw")
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("BEGIN IMMEDIATE")
        try:
            yield connection
        except BaseException:
            connection.rollback()
            raise
        connection.commit()
    finally:
        connection.close()


def today():
    return datetime.now(TIME_ZONE).date()


def first_day(day):
    return day.replace(day=1)


def add_months(day, months):
    """First day of the month that is `months` after the month of `day`."""
    years, month = divmod(day.month - 1 + months, 12)
    return date(day.year + years, month + 1, 1)


def last_day(day):
    return add_months(day, 1) - timedelta(days=1)


def utc_now():
    return datetime.now(UTC).strftime(TIMESTAMP_FORMAT)


def month_limits_utc(day):
    """UTC timestamps of the start of the month of `day` and of the following month."""
    return tuple(
        datetime.combine(first, time(), TIME_ZONE).astimezone(UTC).strftime(TIMESTAMP_FORMAT)
        for first in (first_day(day), add_months(day, 1))
    )
