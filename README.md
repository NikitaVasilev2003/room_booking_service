# Room Booking Service

API бронирования переговорок: комнаты, расписание (слоты 30 мин, UTC), брони, роли `admin` / `user`, JWT (`/dummyLogin`, плюс `/register` и `/login`). Стек: **FastAPI**, **PostgreSQL**, **SQLAlchemy 2 async**, **Alembic**, **Pydantic v2**.

Контракт: [`api.yaml`](api.yaml). OpenAPI из кода: `/docs`, `/redoc`, `/openapi.json`.

---

## Запуск (Docker)

Из корня репозитория:

```bash
docker compose up --build
# фон: docker compose up --build -d
```

Сервис слушает **8080**. PostgreSQL доступен с хоста на **localhost:5432** (user/password `postgres`, БД `booking`) — удобно для GUI. При занятом 5432 задайте, например, `POSTGRES_PORT=5433` в окружении или в `.env` рядом с compose.

Проверка API (как в CI):

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8080/
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8080/_info
```

Ожидается `200`. Дальше удобнее **http://localhost:8080/docs**.

Пример авторизации:

```bash
curl -s -X POST http://localhost:8080/dummyLogin \
  -H "Content-Type: application/json" \
  -d '{"role":"admin"}'
# далее: Authorization: Bearer <token>
```

Демо-данные (нужен запущенный `app`, dummy-пользователи создаются при старте приложения):

```bash
make seed
```

Остановка и сброс данных БД:

```bash
make down
```

**Требования:** Docker + Compose v2. Python/Poetry нужны только для тестов и линтера на хосте.

---

## Переменные окружения (`app` в compose)

Дефолты заданы в `docker-compose.yaml`, отдельный `.env` не обязателен.

| Переменная | Смысл |
|------------|--------|
| `DATABASE_URL` | `postgresql+asyncpg://…` |
| `DB_ECHO` | SQL в лог |
| `API_V1_PREFIX` | Префикс роутов (часто пусто) |
| `CONFERENCE_SERVICE_URL` | URL мока конференции |
| `CONFERENCE_SERVICE_TIMEOUT_SECONDS` | Таймаут HTTP |

Шаблон для локальной правки: `booking/.env.example` → `booking/.env`.

---

## Слоты

На запрос списка слотов за дату: интервалы по расписанию **записываются в БД** идемпотентно (`ON CONFLICT DO NOTHING`). `slotId` — **UUID5** от `(room_id, start_utc)`. Без расписания у комнаты список пустой.

## Conference link (опционально)

`createConferenceLink: true` → HTTP к моку (`conference-mock`). Ошибка/таймаут: бронь создаётся, `conferenceLink` = `null`.

---

## Тесты и линтер

```bash
cd booking && python3.12 -m venv .venv && source .venv/bin/activate
pip install poetry && poetry install --with dev
poetry run pytest tests/ -v --cov=. --cov-fail-under=40
```

С корня: `make test`, `make lint` (Ruff). В pytest БД — **SQLite in-memory** (`tests/conftest.py`); прод — Postgres в Docker.

---

## Makefile

| Команда | Действие |
|---------|----------|
| `make up` | `docker compose up --build` |
| `make down` | `docker compose down -v` |
| `make seed` | Сид в работающий контейнер `app` |
| `make test` / `make lint` | Pytest / Ruff |

---

## Каталоги

`booking/` — Poetry, `main.py`, `core/`, `auth/`, `routers/`, `services/`, `alembic/`. `conference_mock/` — мок внешнего сервиса.

E2E в GitHub: workflow **Проверочные тесты** — `docker compose`, затем agoge на `localhost:8080`.
