import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parents[3] / ".env"
load_dotenv(dotenv_path=ENV_PATH)


def _normalize_provider(value: str) -> str:
    normalized = value.strip().lower()
    if normalized in ("claude", "anthropic"):
        return "anthropic"
    if normalized in ("google", "gemini"):
        return "gemini"
    return normalized or "auto"


@dataclass(frozen=True)
class Settings:
    google_api_key: str
    gemini_chat_model: str
    gemini_structurer_model: str
    gemini_judge_model: str
    gemini_fallback_model: str
    gemini_embedding_model: str
    gemini_timeout_seconds: float
    gemini_max_retries: int
    mongodb_uri: str
    mongodb_db_name: str
    mongodb_specs_collection: str
    mongodb_vectors_collection: str
    mongodb_vector_index_name: str
    google_oauth_credentials_file: str
    google_oauth_token_file: str
    google_docs_folder_id: str
    erpnext_base_url: str
    erpnext_api_key: str
    erpnext_api_secret: str
    build_cooldown_seconds: int
    jwt_secret: str
    jwt_algorithm: str
    jwt_access_token_expire_minutes: int
    uniqueness_threshold: float
    agent2_build_provider: str = "auto"
    groq_api_key: str = ""
    anthropic_api_key: str = ""
    anthropic_chat_model: str = "claude-sonnet-4-6"
    anthropic_structurer_model: str = "claude-haiku-4-5-20251001"
    anthropic_judge_model: str = "claude-haiku-4-5-20251001"
    anthropic_fallback_model: str = "claude-haiku-4-5-20251001"
    anthropic_timeout_seconds: float = 120.0
    anthropic_max_retries: int = 1
    anthropic_max_tokens: int = 64000
    llm_provider: str = "auto"

    @property
    def effective_llm_provider(self) -> str:
        provider = _normalize_provider(self.llm_provider)
        if provider != "auto":
            return provider
        if self.anthropic_api_key:
            return "anthropic"
        return "gemini"

    @property
    def effective_build_provider(self) -> str:
        provider = _normalize_provider(self.agent2_build_provider)
        if provider == "auto":
            return self.effective_llm_provider
        return provider


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    load_dotenv(dotenv_path=ENV_PATH)
    return Settings(
        google_api_key=os.getenv("GOOGLE_API_KEY", "").strip(),
        gemini_chat_model=os.getenv("GEMINI_CHAT_MODEL", "gemini-3.5-flash-lite").strip(),
        gemini_structurer_model=os.getenv("GEMINI_STRUCTURER_MODEL", "gemini-3.5-flash-lite").strip(),
        gemini_judge_model=os.getenv("GEMINI_JUDGE_MODEL", "gemini-3.5-flash-lite").strip(),
        gemini_fallback_model=os.getenv("GEMINI_FALLBACK_MODEL", "gemini-2.5-flash").strip(),
        gemini_embedding_model=os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001").strip(),
        gemini_timeout_seconds=float(os.getenv("GEMINI_TIMEOUT_SECONDS", "30").strip()),
        gemini_max_retries=int(os.getenv("GEMINI_MAX_RETRIES", "1").strip()),
        mongodb_uri=os.getenv("MONGODB_URI", "").strip(),
        mongodb_db_name=os.getenv("MONGODB_DB_NAME", "youi").strip(),
        mongodb_specs_collection=os.getenv("MONGODB_SPECS_COLLECTION", "design_specs").strip(),
        mongodb_vectors_collection=os.getenv("MONGODB_VECTORS_COLLECTION", "design_specs_vectors").strip(),
        mongodb_vector_index_name=os.getenv("MONGODB_VECTOR_INDEX_NAME", "youi_spec_vector_index").strip(),
        google_oauth_credentials_file=os.getenv("GOOGLE_OAUTH_CREDENTIALS_FILE", "credentials.json").strip(),
        google_oauth_token_file=os.getenv("GOOGLE_OAUTH_TOKEN_FILE", "token.json").strip(),
        google_docs_folder_id=os.getenv("GOOGLE_DOCS_FOLDER_ID", "default").strip(),
        erpnext_base_url=os.getenv("ERPNEXT_BASE_URL", "").strip(),
        erpnext_api_key=os.getenv("ERPNEXT_API_KEY", "").strip(),
        erpnext_api_secret=os.getenv("ERPNEXT_API_SECRET", "").strip(),
        build_cooldown_seconds=int(os.getenv("BUILD_COOLDOWN_SECONDS", "86400")),
        jwt_secret=os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production").strip(),
        jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256").strip(),
        jwt_access_token_expire_minutes=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30").strip()),
        uniqueness_threshold=float(os.getenv("UNIQUENESS_THRESHOLD", "50").strip()),
        agent2_build_provider=_normalize_provider(os.getenv("AGENT2_BUILD_PROVIDER", "auto")),
        groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", "").strip(),
        anthropic_chat_model=os.getenv("ANTHROPIC_CHAT_MODEL", "claude-sonnet-4-6").strip(),
        anthropic_structurer_model=os.getenv("ANTHROPIC_STRUCTURER_MODEL", "claude-haiku-4-5-20251001").strip(),
        anthropic_judge_model=os.getenv("ANTHROPIC_JUDGE_MODEL", "claude-haiku-4-5-20251001").strip(),
        anthropic_fallback_model=os.getenv("ANTHROPIC_FALLBACK_MODEL", "claude-haiku-4-5-20251001").strip(),
        anthropic_timeout_seconds=float(os.getenv("ANTHROPIC_TIMEOUT_SECONDS", "120").strip()),
        anthropic_max_retries=int(os.getenv("ANTHROPIC_MAX_RETRIES", "1").strip()),
        anthropic_max_tokens=int(os.getenv("ANTHROPIC_MAX_TOKENS", "64000").strip()),
        llm_provider=_normalize_provider(os.getenv("LLM_PROVIDER", "auto")),
    )
