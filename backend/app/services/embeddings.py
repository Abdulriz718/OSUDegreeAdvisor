import math
import hashlib
from typing import List
import httpx
from app.core.config import settings


class EmbeddingService:
    """Generates vector embeddings for course text and student queries.
    
    Supports OpenAI API when configured with an API key, and provides a 
    deterministic local dense vector generator as fallback for offline testing.
    """

    def __init__(self):
        self.dimension = settings.EMBEDDING_DIMENSION
        self.provider = settings.EMBEDDING_PROVIDER.lower()
        self.api_key = settings.LLM_API_KEY.strip()

    def get_embedding(self, text: str) -> List[float]:
        """Generate embedding vector for a single string."""
        if not text:
            return [0.0] * self.dimension

        if self.api_key and self.provider == "openai":
            try:
                return self._get_openai_embedding(text)
            except Exception as e:
                # Fallback on network or auth failure
                return self._get_deterministic_embedding(text)

        return self._get_deterministic_embedding(text)

    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        return [self.get_embedding(t) for t in texts]

    def _get_openai_embedding(self, text: str) -> List[float]:
        """Fetch embedding from OpenAI API."""
        url = "https://api.openai.com/v1/embeddings"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "input": text,
            "model": settings.EMBEDDING_MODEL
        }
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            return data["data"][0]["embedding"]

    def _get_deterministic_embedding(self, text: str) -> List[float]:
        """Generate a deterministic normalized dense vector for testing without external API key.
        
        Uses n-gram and word-level hash hashing into dimension buckets,
        followed by L2 normalization to enable exact cosine similarity.
        """
        vector = [0.0] * self.dimension
        cleaned = text.lower().strip()
        words = cleaned.split()

        # Word-level features
        for weight, token in enumerate(words, start=1):
            h = int(hashlib.sha256(token.encode("utf-8")).hexdigest(), 16)
            idx = h % self.dimension
            vector[idx] += 1.0 + (0.05 * (h % 10))

        # Character 3-grams for substring matching
        for i in range(len(cleaned) - 2):
            gram = cleaned[i:i+3]
            h = int(hashlib.md5(gram.encode("utf-8")).hexdigest(), 16)
            idx = h % self.dimension
            vector[idx] += 0.5

        # L2 normalize
        norm = math.sqrt(sum(v * v for v in vector))
        if norm > 0:
            vector = [v / norm for v in vector]

        return vector


embedding_service = EmbeddingService()
