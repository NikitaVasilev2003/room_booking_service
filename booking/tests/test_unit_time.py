from datetime import UTC, date, time

import pytest

from services.time_utils import iter_slot_intervals, parse_hhmm_utc, utc_day_bounds


def test_parse_hhmm_utc_ok() -> None:
    t = parse_hhmm_utc("09:30")
    assert t.hour == 9 and t.minute == 30
    assert t.tzinfo == UTC


def test_parse_hhmm_utc_invalid() -> None:
    with pytest.raises(ValueError):
        parse_hhmm_utc("25:00")
    with pytest.raises(ValueError):
        parse_hhmm_utc("bad")


def test_utc_day_bounds() -> None:
    a, b = utc_day_bounds(date(2024, 6, 10))
    assert a.isoformat() == "2024-06-10T00:00:00+00:00"
    assert (b - a).total_seconds() == 86400


def test_iter_slot_intervals_counts() -> None:
    day = date(2024, 6, 10)
    st = time(9, 0, tzinfo=UTC)
    et = time(10, 0, tzinfo=UTC)
    slots = list(iter_slot_intervals(day, st, et))
    assert len(slots) == 2
    assert slots[0][0].hour == 9
    assert slots[1][1].hour == 10


def test_iter_slot_intervals_empty_when_end_before_start() -> None:
    day = date(2024, 6, 10)
    st = time(18, 0, tzinfo=UTC)
    et = time(9, 0, tzinfo=UTC)
    assert list(iter_slot_intervals(day, st, et)) == []
