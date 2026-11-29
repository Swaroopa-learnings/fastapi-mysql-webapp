"""Application settings, loaded from environment variables / the .env file.

Every other module should import `settings` from here instead of reading
environment variables directly, so all configuration lives in one place.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Each attribute maps to an environment variable of the same name
    # (case-insensitive). Type hints are enforced: DB_PORT="abc" fails at startup.
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str  # no default: must be present in .env (may be empty if root has no password)
    DB_NAME: str = "product_db"

    # Frontend origins allowed to call this API from a browser (CORS).
    # Comma-separated, e.g. "http://localhost:5500,https://shop.example.com".
    # An origin is scheme + host + port, so localhost and 127.0.0.1 are different.
    CORS_ORIGINS: str = "http://localhost:5500,http://127.0.0.1:5500"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    model_config = SettingsConfigDict(
        env_file=".env",            # read values from .env in the directory you start the server from
        env_file_encoding="utf-8",
        extra="ignore",             # ignore unrelated variables in .env
    )


# Created once at import time and shared by the whole app.
settings = Settings()
