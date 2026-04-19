import threading
import chromadb
from app.core.config import settings

_lock = threading.Lock()
_client: chromadb.ClientAPI | None = None


def get_client() -> chromadb.ClientAPI:
    """Return a singleton ChromaDB client, safe for multi-threaded access."""
    global _client
    with _lock:
        if _client is None:
            _client = chromadb.PersistentClient(path=settings.CHROMA_DB_PATH)
    return _client


def get_collection(name: str) -> chromadb.Collection:
    return get_client().get_or_create_collection(name)
