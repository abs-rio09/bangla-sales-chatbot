"""Turn text into a 384-number vector so pgvector can find similar text (Day 4).

Two backends (choose with EMBEDDER in .env):
- "ngram" (default): hashes character n-grams of the normalized text.
  Works offline, very fast, good for short shop questions where the same
  words appear (after Banglish -> Bangla). It does not understand meaning.
- "sentence-transformers": a real multilingual model (paraphrase-multilingual-
  MiniLM-L12-v2, also 384 numbers). Better for different wording with the same
  meaning. After switching, run:  python -m scripts.reindex
"""
import math
import re
import zlib
from functools import lru_cache

from app.config import settings
from app.nlp.normalizer import normalize

DIM = 384


def _ngram_vector(text: str) -> list[float]:
    text = normalize(text).lower()
    words = re.findall(r"[a-z0-9]+|[ঀ-৿]+", text)
    vec = [0.0] * DIM
    for w in words:
        # whole word: strong signal
        vec[zlib.crc32(("w:" + w).encode()) % DIM] += 2.0
        # character 3-grams: catch spelling variants ("kurtita" ~ "kurti")
        padded = f" {w} "
        for i in range(len(padded) - 2):
            vec[zlib.crc32(padded[i:i + 3].encode()) % DIM] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


@lru_cache(maxsize=1)
def _st_model():
    from sentence_transformers import SentenceTransformer  # optional dependency
    return SentenceTransformer(settings.embedding_model)


def embed(text: str) -> list[float]:
    if settings.embedder == "sentence-transformers":
        # normalize Banglish first: the model knows Bangla, not Banglish
        text = normalize(text)
        if "e5" in settings.embedding_model:
            text = "query: " + text  # e5 models expect this prefix
        return _st_model().encode(text, normalize_embeddings=True).tolist()
    return _ngram_vector(text)
