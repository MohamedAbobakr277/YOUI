from dataclasses import dataclass
from functools import lru_cache
from typing import Any
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_mongodb import MongoDBAtlasVectorSearch
from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database
from app.config.settings import get_settings


@dataclass(frozen=True)
class MongoDBResources:
    client: MongoClient[dict[str, Any]]
    database: Database[dict[str, Any]]
    specs_collection: Collection[dict[str, Any]]
    vectors_collection: Collection[dict[str, Any]]
    vector_store: MongoDBAtlasVectorSearch | None


@lru_cache(maxsize=1)
def get_mongo_client() -> MongoClient[dict[str, Any]]:
    settings = get_settings()
    if not settings.mongodb_uri:
        raise ValueError("MONGODB_URI is missing in environment variables.")
    return MongoClient(settings.mongodb_uri)


def get_database(client: MongoClient[dict[str, Any]] | None = None) -> Database[dict[str, Any]]:
    settings = get_settings()
    active_client = client if client is not None else get_mongo_client()
    return active_client[settings.mongodb_db_name]


def get_specs_collection(database: Database[dict[str, Any]] | None = None) -> Collection[dict[str, Any]]:
    settings = get_settings()
    active_db = database if database is not None else get_database()
    return active_db[settings.mongodb_specs_collection]


def get_vectors_collection(database: Database[dict[str, Any]] | None = None) -> Collection[dict[str, Any]]:
    settings = get_settings()
    active_db = database if database is not None else get_database()
    return active_db[settings.mongodb_vectors_collection]


def get_embeddings() -> GoogleGenerativeAIEmbeddings:
    settings = get_settings()
    if not settings.google_api_key:
        raise ValueError("GOOGLE_API_KEY is missing in environment variables.")
    return GoogleGenerativeAIEmbeddings(
        model=settings.gemini_embedding_model,
        google_api_key=settings.google_api_key,
    )


def get_vector_store(
    vectors_collection: Collection[dict[str, Any]] | None = None,
    embeddings: GoogleGenerativeAIEmbeddings | None = None,
) -> MongoDBAtlasVectorSearch:
    settings = get_settings()
    active_collection = vectors_collection if vectors_collection is not None else get_vectors_collection()
    active_embeddings = embeddings or get_embeddings()
    return MongoDBAtlasVectorSearch(
        collection=active_collection,
        embedding=active_embeddings,
        index_name=settings.mongodb_vector_index_name,
        text_key="text",
        embedding_key="embedding",
        relevance_score_fn="cosine",
    )


def get_mongodb_resources() -> MongoDBResources:
    client = get_mongo_client()
    database = get_database(client)
    specs_collection = get_specs_collection(database)
    vectors_collection = get_vectors_collection(database)
    vector_store: MongoDBAtlasVectorSearch | None = None
    if get_settings().google_api_key:
        try:
            vector_store = get_vector_store(vectors_collection)
        except Exception:
            vector_store = None
    return MongoDBResources(
        client=client,
        database=database,
        specs_collection=specs_collection,
        vectors_collection=vectors_collection,
        vector_store=vector_store,
    )
