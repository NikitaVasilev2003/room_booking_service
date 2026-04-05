import uuid

# Фиксированные UUID для /dummyLogin (стабильные для e2e)
DUMMY_ADMIN_USER_ID = uuid.UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
DUMMY_USER_USER_ID = uuid.UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb")

DUMMY_ADMIN_EMAIL = "admin@dummy.test"
DUMMY_USER_EMAIL = "user@dummy.test"

# Детерминированные id слотов: uuid5 от пары (room_id, start UTC ISO)
SLOT_UUID_NAMESPACE = uuid.UUID("018e23d5-6b0a-7d1c-8e9f-0a1b2c3d4e5f")
