import uuid
from datetime import UTC, datetime

from services.slots_service import deterministic_slot_id


def test_deterministic_slot_id_stable() -> None:
    room = uuid.uuid4()
    start = datetime(2024, 6, 10, 9, 0, tzinfo=UTC)
    a = deterministic_slot_id(room, start)
    b = deterministic_slot_id(room, start)
    assert a == b
    assert a.version == 5


def test_deterministic_slot_id_differs_by_start() -> None:
    room = uuid.uuid4()
    from datetime import UTC, datetime

    a = deterministic_slot_id(room, datetime(2024, 6, 10, 9, 0, tzinfo=UTC))
    b = deterministic_slot_id(room, datetime(2024, 6, 10, 9, 30, tzinfo=UTC))
    assert a != b
