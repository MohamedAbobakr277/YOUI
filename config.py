import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=ENV_PATH)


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
    mongodb_db_name: str
    mongodb_specs_collection: str
    mongodb_vectors_collection: str
    mongodb_vector_index_name: str


def get_settings() -> Settings:
    load_dotenv(dotenv_path=ENV_PATH)
    return Settings(
        google_api_key=os.getenv("GOOGLE_API_KEY", "").strip(),
        gemini_chat_model=os.getenv("GEMINI_CHAT_MODEL", "gemini-3.5-flash-lite").strip(),
        gemini_structurer_model=os.getenv("GEMINI_STRUCTURER_MODEL", "gemini-3.5-flash-lite").strip(),
        gemini_judge_model=os.getenv("GEMINI_JUDGE_MODEL", "gemini-3.5-flash-lite").strip(),
        gemini_embedding_model=os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001").strip(),
        gemini_timeout_seconds=float(os.getenv("GEMINI_TIMEOUT_SECONDS", "30").strip()),
        gemini_max_retries=int(os.getenv("GEMINI_MAX_RETRIES", "1").strip()),
        mongodb_uri=os.getenv("MONGODB_URI", "").strip(),
        mongodb_db_name=os.getenv("MONGODB_DB_NAME", "youi").strip(),
        mongodb_specs_collection=os.getenv("MONGODB_SPECS_COLLECTION", "design_specs").strip(),
        mongodb_vectors_collection=os.getenv("MONGODB_VECTORS_COLLECTION", "design_specs_vectors").strip(),
        mongodb_vector_index_name=os.getenv("MONGODB_VECTOR_INDEX_NAME", "youi_spec_vector_index").strip(),
    )
