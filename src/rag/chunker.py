"""Semantic chunking strategies for knowledge base documents."""

import re
from typing import List, Dict


class SemanticChunker:
    """Markdown-aware semantic chunker with configurable size and overlap."""

    def __init__(self, chunk_size: int = 800, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk(self, text: str, source: str = "") -> List[Dict]:
        if not text.strip():
            return []
        sections = self._split_by_headers(text)
        chunks = []
        for section_title, section_text in sections:
            if not section_text.strip():
                continue
            if self._estimate_tokens(section_text) <= self.chunk_size:
                chunks.append({"content": section_text.strip(), "source": source, "section": section_title})
            else:
                sub_chunks = self._split_by_paragraphs(section_text, section_title)
                chunks.extend(sub_chunks)
        for i, chunk in enumerate(chunks):
            chunk["index"] = i
            if "source" not in chunk:
                chunk["source"] = source
        return chunks

    def _split_by_headers(self, text: str) -> List[tuple]:
        lines = text.split("\n")
        sections = []
        current_title = ""
        current_text: list[str] = []
        for line in lines:
            if re.match(r"^#{1,3}\s", line):
                if current_text:
                    sections.append((current_title, "\n".join(current_text)))
                current_title = line.strip()
                current_text = []
            else:
                current_text.append(line)
        if current_text:
            sections.append((current_title, "\n".join(current_text)))
        if not sections:
            sections.append(("", text))
        return sections

    def _split_by_paragraphs(self, text: str, section_title: str) -> List[Dict]:
        paragraphs = re.split(r"\n\n+", text)
        chunks = []
        current_chunk: list[str] = []
        current_size = 0
        for para in paragraphs:
            para_size = self._estimate_tokens(para)
            if current_size + para_size > self.chunk_size and current_chunk:
                chunk_text = "\n\n".join(current_chunk)
                chunks.append({"content": chunk_text.strip(), "section": section_title})
                overlap_text = ""
                overlap_chunk: list[str] = []
                for p in reversed(current_chunk):
                    candidate = p + ("\n\n" + overlap_text if overlap_text else "")
                    if self._estimate_tokens(candidate) <= self.chunk_overlap:
                        overlap_chunk.insert(0, p)
                        overlap_text = candidate
                    else:
                        break
                current_chunk = overlap_chunk
                current_size = self._estimate_tokens(overlap_text) if overlap_text else 0
            current_chunk.append(para)
            current_size += para_size
        if current_chunk:
            chunks.append({"content": "\n\n".join(current_chunk).strip(), "section": section_title})
        return chunks

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        return len(text) // 2
