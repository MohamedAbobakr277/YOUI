import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parents[3] / ".env"
load_dotenv(dotenv_path=ENV_PATH)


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
    agent2_build_provider: str = "gemini"
    groq_api_key: str = ""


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
        agent2_build_provider=os.getenv("AGENT2_BUILD_PROVIDER", "gemini").strip().lower(),
        groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
    )
