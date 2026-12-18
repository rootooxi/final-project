from secrets import token_urlsafe

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    APP_NAME: str
    CALENDAR_BASE_URL: str

    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    POSTGRES_HOST: str
    POSTGRES_PORT: int

    JWT_SECRET: SecretStr = Field(
        default_factory=lambda: SecretStr(token_urlsafe(48)), min_length=32
    )
    TOKEN_TTL_MINUTES: int = Field(default=60, gt=0)

    DEMO_ALICE_PASSWORD: SecretStr | None = None
    DEMO_BOB_PASSWORD: SecretStr | None = None
    DEMO_ADMIN_PASSWORD: SecretStr | None = None


settings = Settings()
