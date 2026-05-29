"""DashScope Text Embedding API wrapper."""

import time
from typing import List
from loguru import logger

from dashscope import TextEmbedding
from tenacity import retry, stop_after_attempt, wait_exponential


class DashScopeEmbedder:
    """Generate embeddings using DashScope's text embedding API."""

    def __init__(self, api_key: str, model: str = "text-embedding-v3", dimension: int = 1024):
        self.api_key = api_key
        self.model = model
        self.dimension = dimension

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=30))
    def embed_single(self, text: str) -> List[float]:
        if not text.strip():
            return [0.0] * self.dimension
        resp = TextEmbedding.call(model=self.model, input=text, api_key=self.api_key)
        if resp.status_code == 200:
            return resp.output["embeddings"][0]["embedding"]
        else:
            raise RuntimeError(f"Embedding API error: {resp.code} - {resp.message}")

    def embed_batch(self, texts: List[str], batch_size: int = 20, delay: float = 0.5) -> List[List[float]]:
        all_embeddings = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            logger.info(f"Embedding batch {i // batch_size + 1}/{(len(texts) - 1) // batch_size + 1} ({len(batch)} texts)")
            for text in batch:
                embedding = self.embed_single(text)
                all_embeddings.append(embedding)
                time.sleep(delay)
        return all_embeddings
