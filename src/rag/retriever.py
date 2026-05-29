"""Hybrid retrieval combining ChromaDB vector search and BM25 keyword search."""

import os
from typing import List, Dict, Optional

import chromadb
from chromadb.config import Settings
from rank_bm25 import BM25Okapi
from loguru import logger


class ChromaDBStore:
    """ChromaDB vector store wrapper."""

    def __init__(self, persist_directory: str, collection_name: str = "knowledge_base"):
        self.persist_directory = persist_directory
        self.collection_name = collection_name
        os.makedirs(persist_directory, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(name=collection_name)

    def add(self, ids: List[str], embeddings: List[List[float]], documents: List[str],
            metadatas: List[Dict]) -> None:
        if not ids:
            return
        self.collection.add(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)
        logger.info(f"Added {len(ids)} chunks to ChromaDB")

    def search(self, query_embedding: List[float], top_k: int = 5) -> List[Dict]:
        if self.collection.count() == 0:
            return []
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self.collection.count()),
            include=["documents", "metadatas", "distances"],
        )
        output = []
        if results["ids"] and results["ids"][0]:
            for i, doc_id in enumerate(results["ids"][0]):
                distance = results["distances"][0][i] if results["distances"] else 0
                output.append({
                    "id": doc_id,
                    "content": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "score": 1 - distance,
                })
        return output

    def count(self) -> int:
        return self.collection.count()

    def clear(self) -> None:
        self.client.delete_collection(self.collection_name)
        self.collection = self.client.create_collection(name=self.collection_name)


class BM25Retriever:
    """BM25 keyword-based retrieval."""

    def __init__(self):
        self.documents: List[str] = []
        self.metadata: List[Dict] = []
        self.ids: List[str] = []
        self.bm25: Optional[BM25Okapi] = None

    def _tokenize(self, text: str) -> List[str]:
        import re
        tokens = re.findall(r'[一-鿿]+|[a-zA-Z]+|\d+', text.lower())
        return tokens

    def index(self, ids: List[str], documents: List[str], metadatas: List[Dict]) -> None:
        self.ids = list(ids)
        self.documents = list(documents)
        self.metadata = list(metadatas)
        tokenized = [self._tokenize(doc) for doc in documents]
        self.bm25 = BM25Okapi(tokenized)
        logger.info(f"BM25 index built with {len(documents)} documents")

    def search(self, query: str, top_k: int = 5) -> List[Dict]:
        if self.bm25 is None or not self.documents:
            return []
        tokenized_query = self._tokenize(query)
        scores = self.bm25.get_scores(tokenized_query)
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        results = []
        for idx in top_indices:
            if scores[idx] > 0:
                results.append({
                    "id": self.ids[idx],
                    "content": self.documents[idx],
                    "metadata": self.metadata[idx],
                    "score": float(scores[idx]),
                })
        return results


class HybridRetriever:
    """Combine vector search and BM25 keyword search with reciprocal rank fusion."""

    def __init__(self, persist_directory: str = "data/chroma_db"):
        self.vector_store = ChromaDBStore(persist_directory)
        self.bm25 = BM25Retriever()

    def add(self, ids: List[str], embeddings: List[List[float]], documents: List[str],
            metadatas: List[Dict]) -> None:
        self.vector_store.add(ids, embeddings, documents, metadatas)
        self.bm25.index(ids, documents, metadatas)

    def search(self, query: str, query_embedding: List[float], top_k: int = 5) -> List[Dict]:
        vector_results = self.vector_store.search(query_embedding, top_k=top_k * 2)
        keyword_results = self.bm25.search(query, top_k=top_k * 2)
        scores: Dict[str, float] = {}
        doc_map: Dict[str, Dict] = {}
        for rank, r in enumerate(vector_results):
            doc_id = r["id"]
            scores[doc_id] = scores.get(doc_id, 0) + 1.0 / (60 + rank + 1)
            doc_map[doc_id] = r
        for rank, r in enumerate(keyword_results):
            doc_id = r["id"]
            scores[doc_id] = scores.get(doc_id, 0) + 1.0 / (60 + rank + 1)
            doc_map[doc_id] = r
        sorted_ids = sorted(scores.keys(), key=lambda k: scores[k], reverse=True)[:top_k]
        results = []
        for doc_id in sorted_ids:
            doc = doc_map[doc_id].copy()
            doc["fusion_score"] = scores[doc_id]
            results.append(doc)
        return results

    def count(self) -> int:
        return self.vector_store.count()

    def clear(self) -> None:
        self.vector_store.clear()
        self.bm25 = BM25Retriever()
