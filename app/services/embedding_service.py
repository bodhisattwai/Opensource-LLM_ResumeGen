from functools import lru_cache

from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-m3"


@lru_cache(maxsize=1)
def get_model() -> SentenceTransformer:
    return SentenceTransformer(MODEL_NAME)


@lru_cache(maxsize=256)
def embed(text: str) -> tuple[float, ...]:
    """Embed text and return as a tuple (hashable, so LRU-cacheable)."""
    model = get_model()
    vec = model.encode(text, normalize_embeddings=True).tolist()
    return tuple(vec)


def embed_batch(texts: list[str]) -> list[list[float]]:
    model = get_model()
    return model.encode(texts, normalize_embeddings=True).tolist()
