import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parents[3] / ".env"
load_dotenv(dotenv_path=ENV_PATH)

_INSECURE_SECRETS = {"", "change-me", "changeme", "secret", "change-me-csrf"}


def _parse_bool_env(name: str) -> bool | None:
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return None
    if raw in {"1", "true", "yes", "on"}:
        return True
    if raw in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"Invalid boolean value for {name}: {raw!r}")


def _parse_cors_origins(raw: str) -> tuple[str, ...]:
    origins = [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]
    return tuple(origins) if origins else ("http://localhost:3000",)


@dataclass(frozen=True)
class Settings:
    google_api_key: str
    gemini_chat_model: str
    gemini_structurer_model: str
    gemini_judge_model: str
    gemini_embedding_model: str
    gemini_timeout_seconds: float
    gemini_max_retries: int
    mongodb_uri: str
    mongodb_database: str
    mongodb_db_name: str
    mongodb_specs_collection: str
    mongodb_vectors_collection: str
    mongodb_vector_index_name: str
    mongodb_users_collection: str
    mongodb_sessions_collection: str
    google_oauth_credentials_file: str
    google_oauth_token_file: str
    google_docs_folder_id: str
    erpnext_base_url: str
    erpnext_api_key: str
    erpnext_api_secret: str
    uniqueness_threshold: float
    jwt_secret_key: str
    jwt_algorithm: str
    jwt_expiry_minutes: int
    app_env: str
    cors_origins: tuple[str, ...]
    auth_cookie_name: str
    csrf_cookie_name: str
    csrf_header_name: str
    csrf_secret_key: str
    cookie_samesite: str
    cookie_domain: str | None
    cookie_secure_override: bool | None
    auth_rate_limit_max_requests: int
    auth_rate_limit_window_seconds: int

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"

    @property
    def cookie_secure(self) -> bool:
        if self.cookie_secure_override is not None:
            return self.cookie_secure_override
        return self.is_production

    @property
    def effective_csrf_secret(self) -> str:
        return self.csrf_secret_key or self.jwt_secret_key


def validate_runtime_settings(settings: Settings) -> None:
    """Validate critical configuration before starting the API server."""
    if "*" in settings.cors_origins:
        raise ValueError("CORS_ORIGINS cannot contain '*' when credentialed cookies are enabled.")

    if settings.cookie_samesite not in {"lax", "strict", "none"}:
        raise ValueError("COOKIE_SAMESITE must be one of: lax, strict, none.")

    if settings.jwt_expiry_minutes <= 0:
        raise ValueError("JWT_EXPIRY_MINUTES must be greater than zero.")

    if not settings.jwt_secret_key:
        raise ValueError("JWT_SECRET_KEY must be configured.")

    if settings.is_production:
        if not settings.mongodb_uri:
            raise ValueError("MONGODB_URI must be configured in production.")
        if settings.jwt_secret_key in _INSECURE_SECRETS or len(settings.jwt_secret_key) < 32:
            raise ValueError(
                "JWT_SECRET_KEY must be a strong secret (at least 32 characters) in production."
            )
        if settings.effective_csrf_secret in _INSECURE_SECRETS or len(settings.effective_csrf_secret) < 32:
            raise ValueError(
                "CSRF_SECRET_KEY (or JWT_SECRET_KEY) must be a strong secret in production."
            )
        if not settings.cookie_secure:
            raise ValueError("COOKIE_SECURE cannot be disabled in production.")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    load_dotenv(dotenv_path=ENV_PATH)
    resolved_db = (
        os.getenv("MONGODB_DATABASE", "").strip()
        or os.getenv("MONGODB_DB_NAME", "").strip()
        or "youi"
    )
    return Settings(
        google_api_key=os.getenv("GOOGLE_API_KEY", "").strip(),
        gemini_chat_model=os.getenv("GEMINI_CHAT_MODEL", "gemini-3.5-flash-lite").strip(),
        gemini_structurer_model=os.getenv("GEMINI_STRUCTURER_MODEL", "gemini-3.5-flash-lite").strip(),
        gemini_judge_model=os.getenv("GEMINI_JUDGE_MODEL", "gemini-3.5-flash-lite").strip(),
        gemini_embedding_model=os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001").strip(),
        gemini_timeout_seconds=float(os.getenv("GEMINI_TIMEOUT_SECONDS", "30").strip()),
        gemini_max_retries=int(os.getenv("GEMINI_MAX_RETRIES", "1").strip()),
        mongodb_uri=os.getenv("MONGODB_URI", "").strip(),
        mongodb_database=resolved_db,
        mongodb_db_name=resolved_db,
        mongodb_specs_collection=os.getenv("MONGODB_SPECS_COLLECTION", "design_specs").strip(),
        mongodb_vectors_collection=os.getenv("MONGODB_VECTORS_COLLECTION", "design_specs_vectors").strip(),
        mongodb_vector_index_name=os.getenv("MONGODB_VECTOR_INDEX_NAME", "youi_spec_vector_index").strip(),
        mongodb_users_collection=os.getenv("MONGODB_USERS_COLLECTION", "users").strip(),
        mongodb_sessions_collection=os.getenv("MONGODB_SESSIONS_COLLECTION", "sessions").strip(),
        google_oauth_credentials_file=os.getenv("GOOGLE_OAUTH_CREDENTIALS_FILE", "credentials.json").strip(),
        google_oauth_token_file=os.getenv("GOOGLE_OAUTH_TOKEN_FILE", "token.json").strip(),
        google_docs_folder_id=os.getenv("GOOGLE_DOCS_FOLDER_ID", "default").strip(),
        erpnext_base_url=os.getenv("ERPNEXT_BASE_URL", "").strip(),
        erpnext_api_key=os.getenv("ERPNEXT_API_KEY", "").strip(),
        erpnext_api_secret=os.getenv("ERPNEXT_API_SECRET", "").strip(),
        uniqueness_threshold=float(os.getenv("UNIQUENESS_THRESHOLD", "50").strip()),
        jwt_secret_key=os.getenv("JWT_SECRET_KEY", "").strip(),
        jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256").strip(),
        jwt_expiry_minutes=int(os.getenv("JWT_EXPIRY_MINUTES", "1440").strip()),
        app_env=os.getenv("APP_ENV", "development").strip().lower(),
        cors_origins=_parse_cors_origins(os.getenv("CORS_ORIGINS", "http://localhost:3000")),
        auth_cookie_name=os.getenv("AUTH_COOKIE_NAME", "youi_access_token").strip(),
        csrf_cookie_name=os.getenv("CSRF_COOKIE_NAME", "youi_csrf_token").strip(),
        csrf_header_name=os.getenv("CSRF_HEADER_NAME", "X-CSRF-Token").strip(),
        csrf_secret_key=os.getenv("CSRF_SECRET_KEY", "").strip(),
        cookie_samesite=os.getenv("COOKIE_SAMESITE", "lax").strip().lower(),
        cookie_domain=os.getenv("COOKIE_DOMAIN", "").strip() or None,
        cookie_secure_override=_parse_bool_env("COOKIE_SECURE"),
        auth_rate_limit_max_requests=int(os.getenv("AUTH_RATE_LIMIT_MAX_REQUESTS", "10").strip()),
        auth_rate_limit_window_seconds=int(os.getenv("AUTH_RATE_LIMIT_WINDOW_SECONDS", "60").strip()),
    )
