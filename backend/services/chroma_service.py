"""
ChromaDB helper — one collection per session.
"""
import chromadb
from chromadb.config import Settings

from state import CHROMA_PERSIST_DIR

_chroma_client: chromadb.ClientAPI | None = None


def get_chroma_client() -> chromadb.ClientAPI:
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(
            path=CHROMA_PERSIST_DIR,
            settings=Settings(anonymized_telemetry=False),
        )
    return _chroma_client


def get_or_create_collection(session_id: str) -> chromadb.Collection:
    client = get_chroma_client()
    collection_name = f"session_{session_id.replace('-', '_')}"
    return client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )


def delete_collection(session_id: str) -> None:
    client = get_chroma_client()
    collection_name = f"session_{session_id.replace('-', '_')}"
    try:
        client.delete_collection(collection_name)
    except Exception:
        pass
