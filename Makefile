.PHONY: up down seed test lint

up:
	docker compose up --build

down:
	docker compose down -v

seed:
	docker compose exec -w /app app /usr/local/bin/python3 scripts/seed.py

test:
	cd booking && poetry run pytest tests/ -v --cov=. --cov-report=term-missing --cov-fail-under=40

lint:
	cd booking && poetry run ruff check .
	cd booking && poetry run ruff format --check .
