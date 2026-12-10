from functools import lru_cache
from sentence_transformers import SentenceTransformer
from app.config import settings

@lru_cache(maxsize=1)
def get_model():
    return SentenceTransformer(settings.EMBEDDING_MODEL)

def embed_text(text: str):
    vector = get_model().encode(text or "", normalize_embeddings=True)
    return vector.tolist()
