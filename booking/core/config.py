from pathlib import Path

from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

# Как в docker-compose: хост `db`, учётные данные postgres/postgres, БД booking.
_DEFAULT_DATABASE_URL = "postgresql+asyncpg://postgres:postgres@db:5432/booking"


class AuthJWT(BaseModel):
    private_key_path: Path = BASE_DIR / "certs" / "jwt-private.pem"
    public_key_path: Path = BASE_DIR / "certs" / "jwt-public.pem"
    algorithm: str = "RS256"
    access_token_expire_minutes: int = 15


class Settings(BaseSettings):
    api_v1_prefix: str = ""
    database_url: str = _DEFAULT_DATABASE_URL
    db_echo: bool = False
    auth_jwt: AuthJWT = AuthJWT()
    conference_service_url: str = "http://localhost:8081/conference"
    conference_service_timeout_seconds: float = 5.0

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
    )


settings = Settings()
