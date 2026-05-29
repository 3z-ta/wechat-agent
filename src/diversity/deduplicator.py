"""MinHash-based content deduplication with LSH indexing."""

from typing import List, Set
from datasketch import MinHash, MinHashLSH
from loguru import logger


class ContentDeduplicator:
    """Detects near-duplicate content using MinHash and LSH."""

    def __init__(self, num_perm: int = 128, threshold: float = 0.6):
        self.num_perm = num_perm
        self.threshold = threshold
        self.lsh = MinHashLSH(threshold=threshold, num_perm=num_perm)
        self.hashes: List[MinHash] = []

    def _create_minhash(self, text: str) -> MinHash:
        m = MinHash(num_perm=self.num_perm)
        tokens = self._tokenize(text)
        for token in tokens:
            m.update(token.encode("utf-8"))
        return m

    def _tokenize(self, text: str) -> Set[str]:
        import re
        cleaned = re.sub(r'\s+', '', text)
        shingles = set()
        for i in range(0, len(cleaned) - 2):
            shingles.add(cleaned[i:i + 3])
        words = re.findall(r'[a-zA-Z]+', text.lower())
        for word in words:
            if len(word) > 3:
                shingles.add(word)
        return shingles

    def add(self, text: str, article_id: int) -> str:
        m = self._create_minhash(text)
        self.lsh.insert(str(article_id), m)
        self.hashes.append(m)
        return m.digest().hex()[:64]

    def check_similarity(self, text: str) -> tuple:
        m = self._create_minhash(text)
        result = self.lsh.query(m)
        if not result:
            return False, [], 0.0
        similar_ids = [int(r) for r in result]
        max_sim = 0.0
        for sid in similar_ids:
            if sid < len(self.hashes):
                sim = m.jaccard(self.hashes[sid])
                max_sim = max(max_sim, sim)
        is_dup = max_sim > self.threshold
        return is_dup, similar_ids, max_sim

    def __len__(self) -> int:
        return len(self.hashes)
