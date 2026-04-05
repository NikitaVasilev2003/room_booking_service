FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends openssl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN python -m venv /venv
ENV PATH="/venv/bin:$PATH"
RUN pip install --no-cache-dir poetry

COPY booking /app

RUN mkdir -p certs \
    && openssl genrsa -out certs/jwt-private.pem 2048 \
    && openssl rsa -in certs/jwt-private.pem -outform PEM -pubout -out certs/jwt-public.pem

RUN poetry config virtualenvs.create false \
    && poetry install --only main --no-interaction --no-ansi

ENV DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/booking
ENV DB_ECHO=false
ENV CONFERENCE_SERVICE_URL=http://conference-mock:8081/conference
ENV CONFERENCE_SERVICE_TIMEOUT_SECONDS=5

EXPOSE 8080

CMD sh -c "alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port 8080"
