"""How values are shown to Brazilian admins."""

from datetime import UTC, date, datetime

from credit_control import db
from credit_control.contracts import format_number as number  # noqa: F401

STATUSES = {"upcoming": "Futuro", "in_force": "Vigente", "ended": "Encerrado"}
ABOUT_TO_END = ":orange-badge[Contrato perto de vencer]"
UNAVAILABLE = "Indisponível"
TYPES = {"BASE_QUOTA": "Cota base", "ADDON_CREDIT": "Crédito adicional"}


def day(iso_date):
    return f"{date.fromisoformat(iso_date):%d/%m/%Y}"


def month(first_day):
    return f"{first_day:%m/%Y}"


def moment(utc_timestamp, seconds=False):
    utc = datetime.strptime(utc_timestamp, db.TIMESTAMP_FORMAT).replace(tzinfo=UTC)
    layout = "%d/%m/%Y %H:%M:%S" if seconds else "%d/%m/%Y %H:%M"
    return utc.astimezone(db.TIME_ZONE).strftime(layout)


def over_allocated(excess):
    return f":red-badge[{number(excess)} acima do teto]"
