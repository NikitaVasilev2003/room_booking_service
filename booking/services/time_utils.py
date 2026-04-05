import re
from datetime import UTC, date, datetime, time, timedelta

_TIME_RE = re.compile(r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$")


def parse_hhmm_utc(s: str) -> time:
    if not _TIME_RE.match(s):
        raise ValueError("invalid time format")
    h, m = map(int, s.split(":"))
    return time(h, m, tzinfo=UTC)


def utc_day_bounds(d: date) -> tuple[datetime, datetime]:
    start = datetime(d.year, d.month, d.day, tzinfo=UTC)
    return start, start + timedelta(days=1)


def iter_slot_intervals(day: date, start_t: time, end_t: time):
    """30-минутные слоты [start, end) в пределах одного календарного дня UTC."""
    day_start = datetime(day.year, day.month, day.day, tzinfo=UTC)
    cursor = day_start.replace(hour=start_t.hour, minute=start_t.minute, second=0, microsecond=0)
    end_dt = day_start.replace(hour=end_t.hour, minute=end_t.minute, second=0, microsecond=0)
    if end_dt <= cursor:
        return
    step = timedelta(minutes=30)
    while cursor + step <= end_dt:
        nxt = cursor + step
        yield cursor, nxt
        cursor = nxt
