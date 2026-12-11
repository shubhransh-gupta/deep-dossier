"""
Local document ingestion for hybrid private + web research.
Reads Markdown, text, JSON, CSV, RST, and PDF files from a local directory.
"""

import logging
from pathlib import Path
from typing import List
from .crawler import ScrapedDocument

logger = logging.getLogger(__name__)

SUPPORTED_TEXT_EXTENSIONS = {".md", ".markdown", ".txt", ".rst", ".csv", ".json", ".py", ".ts"}
SUPPORTED_PDF_EXTENSIONS = {".pdf"}


def ingest_local_directory(
    directory: Path,
    max_files: int = 20,
    max_chars_per_file: int = 60000,
) -> List[ScrapedDocument]:
    """Recursively ingest supported local files into ScrapedDocument objects."""
    root = Path(directory)
    if not root.exists() or not root.is_dir():
        return []

    docs: List[ScrapedDocument] = []
    files = sorted(
        p for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in (SUPPORTED_TEXT_EXTENSIONS | SUPPORTED_PDF_EXTENSIONS)
    )[:max_files]

    for file_path in files:
        uri = f"file://{file_path.resolve()}"
        try:
            if file_path.suffix.lower() in SUPPORTED_PDF_EXTENSIONS:
                text = _read_pdf_file(file_path)
            else:
                text = file_path.read_text(encoding="utf-8", errors="replace").strip()

            if not text:
                continue

            if len(text) > max_chars_per_file:
                text = text[:max_chars_per_file] + "\n...[truncated for length]..."

            docs.append(
                ScrapedDocument(
                    url=uri,
                    title=f"Local: {file_path.name}",
                    text_content=text,
                    char_count=len(text),
                    success=True,
                )
            )
        except Exception as e:
            logger.debug(f"Failed to ingest local file {file_path}: {e}")

    return docs


def _read_pdf_file(path: Path) -> str:
    import pypdf

    reader = pypdf.PdfReader(str(path))
    parts = []
    for page in reader.pages[:25]:
        extracted = page.extract_text()
        if extracted:
            parts.append(extracted)
    return "\n".join(parts).strip()
