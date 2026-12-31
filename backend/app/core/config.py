"""Application settings, read from environment variables (prefix AC_) or backend/.env."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SECRET = "dev-only-insecure-secret-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="AC_", extra="ignore")

    app_name: str = "AYUVIA API"
    environment: str = "development"  # development | test | staging | production

    # SQLite for local development; PostgreSQL in staging/production, e.g.
    # postgresql+psycopg://aarogya:aarogya@localhost:5432/aarogya
    database_url: str = "sqlite:///./aarogya_dev.db"

    jwt_secret: str = DEV_SECRET
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60

    otp_length: int = 6
    otp_ttl_minutes: int = 10
    otp_max_attempts: int = 5
    otp_max_sends_per_hour: int = 5
    # With no SMS provider connected, development builds return the OTP in the API
    # response so the flow can be tested. Ignored outside development.
    dev_expose_otp: bool = True

    # Optional AI step in the symptom checker (see app/modules/symptom_checker/ai.py). Off by default.
    # Credentials: AC_ANTHROPIC_API_KEY, or leave empty to use ANTHROPIC_API_KEY / an `ant auth login` profile.
    symptom_ai_enabled: bool = False
    symptom_ai_model: str = "claude-opus-5-5"
    symptom_ai_timeout_seconds: float = 20.0
    anthropic_api_key: str | None = None

    # Medication data sources (see app/knowledge/sources/registry.py and docs/medication-data-sources.md).
    # openFDA works without a key at 1,000 requests/day; a free key raises that to 120,000.
    openfda_api_key: str | None = None
    # ABDM Drug Registry: register at sandbox.abdm.gov.in first. Until these are set, the ABDM connector refuses to run.
    abdm_base_url: str | None = None          # e.g. the sandbox gateway base URL given at onboarding
    abdm_session_path: str = "/gateway/v0.5/sessions"
    abdm_drug_search_path: str | None = None  # from the Drug Registry API documentation given at onboarding
    abdm_client_id: str | None = None
    abdm_client_secret: str | None = None
    # Set to true only after AYUVIA holds the licence. Until then ATC codes are stored but not shown publicly,
    # and SNOMED CT codes are not stored.
    atc_licensed: bool = False
    snomed_licensed: bool = False

    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    @property
    def is_dev(self) -> bool:
        return self.environment == "development"

    def validate_for_runtime(self) -> None:
        if self.environment in {"staging", "production"}:
            if self.jwt_secret == DEV_SECRET or len(self.jwt_secret) < 32:
                raise RuntimeError("AC_JWT_SECRET must be set to a strong secret (32+ chars) outside development.")
            if self.database_url.startswith("sqlite"):
                raise RuntimeError("Use PostgreSQL (AC_DATABASE_URL) outside development.")


@lru_cache
def get_settings() -> Settings:
    return Settings()
