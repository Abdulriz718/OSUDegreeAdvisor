"""Local sentence embeddings (ONNX, CPU). No API key and no per-query cost."""
from functools import lru_cache

import numpy as np
from fastembed import TextEmbedding

from app.core.config import ROOT, settings


@lru_cache(maxsize=1)
def _model() -> TextEmbedding:
    return TextEmbedding(settings.EMBED_MODEL, cache_dir=str(ROOT / ".cache" / "fastembed"))


def embed_documents(texts: list[str]) -> list[np.ndarray]:
    return list(_model().embed(texts))


def embed_query(text: str) -> np.ndarray:
    return next(iter(_model().query_embed(text)))
