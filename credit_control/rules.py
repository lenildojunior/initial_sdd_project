"""Pure credit calculations over the contracts of one client."""

import math
from datetime import date

ALERT_DAYS = {"BASE_QUOTA": 30, "ADDON_CREDIT": 7}


def in_force(contract, day):
    return contract["start_date"] <= day.isoformat() <= contract["end_date"]


def cap(contracts, day):
    return quota(contracts, None, day)


def quota(contracts, user_id, day):
    """Credits of one user on a day. With user_id None, those of the client itself."""
    return sum(c["credits"] for c in contracts if c["user_id"] == user_id and in_force(c, day))


def allocated(contracts, day):
    return sum(c["credits"] for c in contracts if c["user_id"] is not None and in_force(c, day))


def unallocated(contracts, day):
    return max(0, cap(contracts, day) - allocated(contracts, day))


def excess(contracts, day):
    return max(0, allocated(contracts, day) - cap(contracts, day))


def status(contract, day):
    if day.isoformat() < contract["start_date"]:
        return "upcoming"
    return "in_force" if in_force(contract, day) else "ended"


def about_to_end(contract, day):
    if contract["credits"] == 0 or not in_force(contract, day):
        return False
    days_left = (date.fromisoformat(contract["end_date"]) - day).days
    return days_left <= ALERT_DAYS[contract["type"]]


def whole(spent):
    """Round spending up to a whole credit, ignoring floating-point noise."""
    return math.ceil(round(spent, 6))


def available(quota_, spent):
    return max(0, quota_ - spent)


def spent_whole_quota(quota_, spent):
    return spent >= quota_ and spent > 0


def quota_range(quota_, unallocated_, spent):
    """Minimum and maximum quota this month. The minimum is None when spending is unknown."""
    return None if spent is None else whole(spent), quota_ + unallocated_


def quota_after_ending(quota_, spent):
    """What stays held until the end of the month when a quota is ended."""
    return min(quota_, whole(spent))
