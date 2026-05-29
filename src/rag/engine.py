"""RAG Engine orchestrator: ingestion + retrieval."""

import uuid
from pathlib import Path
from typing import List, Dict

from loguru import logger
from ..config import AgentConfig
from .ingestion import DocumentParser, DocumentDiscovery
from .chunker import SemanticChunker
from .embedder import DashScopeEmbedder
from .retriever import HybridRetriever


class RAGEngine:
    """Orchestrates document ingestion, embedding, and retrieval."""

    def __init__(self, config: AgentConfig):
        self.config = config
        kb_config = config.knowledge_base
        self.kb_directory = kb_config.directory
        self.parser = DocumentParser()
        self.discovery = DocumentDiscovery(
            kb_directory=kb_config.directory,
            supported_extensions=kb_config.supported_extensions,
        )
        self.chunker = SemanticChunker(
            chunk_size=kb_config.chunking.chunk_size,
            chunk_overlap=kb_config.chunking.chunk_overlap,
        )
        self.embedder = DashScopeEmbedder(
            api_key=config.dashscope.api_key,
            model=config.dashscope.embedding.model,
            dimension=config.dashscope.embedding.dimension,
        )
        data_dir = Path(config.app.data_dir)
        self.retriever = HybridRetriever(persist_directory=str(data_dir / "chroma_db"))
        self._ingested = False

    def ingest_all(self, force: bool = False) -> int:
        if self._ingested and not force:
            logger.info("Documents already ingested, skipping.")
            return self.retriever.count()
        files = self.discovery.discover_with_metadata()
        if not files:
            logger.warning("No documents found in knowledge base.")
            return 0
        all_ids, all_embeddings, all_documents, all_metadatas = [], [], [], []
        for file_meta in files:
            logger.info(f"Processing: {file_meta['relative_path']}")
            text = self.parser.parse(file_meta["filepath"])
            if not text:
                continue
            chunks = self.chunker.chunk(text, source=file_meta["relative_path"])
            chunk_texts = [c["content"] for c in chunks]
            chunk_ids = [str(uuid.uuid4()) for _ in chunks]
            chunk_metadatas = [{
                "topic": file_meta["topic"], "source": file_meta["relative_path"],
                "filename": file_meta["filename"], "section": c.get("section", ""),
                "chunk_index": c.get("index", i),
            } for i, c in enumerate(chunks)]
            embeddings = self.embedder.embed_batch(chunk_texts)
            all_ids.extend(chunk_ids)
            all_embeddings.extend(embeddings)
            all_documents.extend(chunk_texts)
            all_metadatas.extend(chunk_metadatas)
        if all_ids:
            self.retriever.add(all_ids, all_embeddings, all_documents, all_metadatas)
            self._ingested = True
            logger.info(f"Ingestion complete: {len(all_ids)} total chunks")
        return len(all_ids)

    def retrieve(self, query: str, top_k: int = 5) -> List[Dict]:
        if self.retriever.count() == 0:
            logger.warning("No documents indexed. Run ingest_all() first.")
            return []
        query_embedding = self.embedder.embed_single(query)
        results = self.retriever.search(query, query_embedding, top_k=top_k)
        return results

    def get_topics(self) -> List[str]:
        files = self.discovery.discover_with_metadata()
        return sorted(set(f["topic"] for f in files))

    def reingest(self) -> int:
        self.retriever.clear()
        self._ingested = False
        return self.ingest_all(force=True)
