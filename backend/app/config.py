
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str

    SECRET_KEY: str

    ALGORITHM: str = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30,
        gt=0,
    )

    # Password reset configuration

    PASSWORD_RESET_TOKEN_EXPIRE_SECONDS: int = Field(
        default=900,
        gt=0,
    )

    FRONTEND_URL: str = "http://localhost:5173"

    # SMTP email configuration

    SMTP_HOST: str | None = None

    SMTP_PORT: int = Field(
        default=587,
        gt=0,
    )

    SMTP_USERNAME: str | None = None

    SMTP_PASSWORD: str | None = None

    SMTP_FROM_EMAIL: str | None = None

    SMTP_USE_TLS: bool = True

    # Existing Gemini configuration

    GEMINI_API_KEY: str | None = None

    # Existing GitHub configuration

    GITHUB_CLIENT_ID: str | None = None
    GITHUB_CLIENT_SECRET: str | None = None
    GITHUB_APP_ID: int | None = None
    GITHUB_APP_SLUG: str = "syncode-repository-intelligence"
    GITHUB_APP_PRIVATE_KEY_PATH: str | None = None
    GITHUB_TOKEN_ENCRYPTION_KEY: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
