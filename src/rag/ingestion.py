"""Document discovery and parsing for knowledge base files."""

from pathlib import Path
from typing import List, Dict
from loguru import logger


class DocumentParser:
    """Parse various document formats into plain text."""

    @staticmethod
    def parse_markdown(filepath: str) -> str:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()

    @staticmethod
    def parse_txt(filepath: str) -> str:
        encodings = ["utf-8", "gbk", "gb2312", "latin-1"]
        for enc in encodings:
            try:
                with open(filepath, "r", encoding=enc) as f:
                    return f.read()
            except (UnicodeDecodeError, UnicodeError):
                continue
        logger.warning(f"Could not decode {filepath}")
        return ""

    @staticmethod
    def parse_pdf(filepath: str) -> str:
        try:
            import fitz
            doc = fitz.open(filepath)
            text_parts = []
            for page in doc:
                text_parts.append(page.get_text())
            doc.close()
            return "\n\n".join(text_parts)
        except Exception as e:
            logger.error(f"Failed to parse PDF {filepath}: {e}")
            return ""

    @staticmethod
    def parse_docx(filepath: str) -> str:
        try:
            from docx import Document
            doc = Document(filepath)
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            return "\n\n".join(paragraphs)
        except Exception as e:
            logger.error(f"Failed to parse DOCX {filepath}: {e}")
            return ""

    def parse(self, filepath: str) -> str:
        ext = Path(filepath).suffix.lower()
        parsers = {
            ".md": self.parse_markdown,
            ".txt": self.parse_txt,
            ".pdf": self.parse_pdf,
            ".docx": self.parse_docx,
        }
        parser = parsers.get(ext)
        if parser is None:
            logger.warning(f"Unsupported file format: {ext}")
            return ""
        return parser(filepath)


class DocumentDiscovery:
    """Discover documents in the knowledge base directory."""

    SUPPORTED_EXTENSIONS = {".md", ".pdf", ".docx", ".txt"}

    def __init__(self, kb_directory: str, supported_extensions: List[str] | None = None):
        self.kb_directory = Path(kb_directory)
        self.supported_exts = set(supported_extensions) if supported_extensions else self.SUPPORTED_EXTENSIONS

    def discover(self) -> List[str]:
        files = []
        if not self.kb_directory.exists():
            logger.warning(f"Knowledge base directory not found: {self.kb_directory}")
            return files
        for ext in self.supported_exts:
            for f in self.kb_directory.rglob(f"*{ext}"):
                files.append(str(f))
        logger.info(f"Discovered {len(files)} documents in {self.kb_directory}")
        return files

    def discover_with_metadata(self) -> List[Dict]:
        filepaths = self.discover()
        result = []
        for filepath in filepaths:
            path = Path(filepath)
            rel_path = path.relative_to(self.kb_directory)
            topic = rel_path.parts[0] if len(rel_path.parts) > 1 else "general"
            result.append({
                "filepath": filepath,
                "relative_path": str(rel_path),
                "topic": topic,
                "filename": path.name,
                "extension": path.suffix.lower(),
            })
        return result
