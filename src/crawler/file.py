import os
import aiofiles
from pathlib import Path
from typing import Any, AsyncIterator

import pypdf
from PIL import Image
import pytesseract

from src.crawler.base import BaseCrawler
from src.crawler.contracts import CanonicalDocument, SourceType
from src.core.observability import logger

class FileCrawler(BaseCrawler):
    """Crawler for local files (PDF, Text)."""

    def __init__(self, root_dir: str, ocr_fallback: bool = True, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.root_dir = Path(root_dir)
        self.ocr_fallback = ocr_fallback

    async def fetch(self, uri: str) -> Path:
        """Validates file existence."""
        path = Path(uri)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {uri}")
        return path

    async def extract(self, path: Path, uri: str) -> str:
        """Extracts text based on file extension."""
        if path.suffix.lower() == ".pdf":
            return await self._extract_pdf(path)
        else:
            return await self._extract_text(path)

    async def _extract_text(self, path: Path) -> str:
        async with aiofiles.open(path, mode="r", encoding="utf-8", errors="ignore") as f:
            return await f.read()

    async def _extract_pdf(self, path: Path) -> str:
        """Hybrid PDF extraction: Native first, then OCR if needed."""
        text = ""
        try:
            # Native extraction
            reader = pypdf.PdfReader(path)
            for page in reader.pages:
                text += page.extract_text() or ""
            
            # Check density
            if len(text.strip()) < 50 and self.ocr_fallback:
                logger.info("pdf_ocr_triggered", file=str(path), native_len=len(text))
                # Note: This part is synchronous and blocking. In a real heavy pipeline, 
                # we should run strict OCR in a separate process or thread pool.
                # For this implementation, we allow blocking or wrap in run_in_executor if needed.
                text = pytesseract.image_to_string(str(path))
                
        except Exception as e:
            logger.error("pdf_extraction_failed", file=str(path), error=str(e))
            raise e
            
        return text

    async def normalize(self, text: str) -> str:
        """Normalizes whitespace."""
        lines = (line.strip() for line in text.splitlines())
        clean_lines = []
        for line in lines:
            if line:
                clean_lines.append(" ".join(line.split()))
        return "\n".join(clean_lines)

    async def run(self, uris: list[str] = None, source_type: SourceType = SourceType.FILE) -> AsyncIterator[CanonicalDocument]:
        """Overrides run to walk directory if uris is None, or process specific files."""
        if uris is None:
            # Walk directory
            uris = [str(p) for p in self.root_dir.rglob("*") if p.is_file() and p.suffix.lower() in [".pdf", ".txt", ".md"]]
            
        await self.load_state()
        for uri in uris:
            yield await self.process_uri(uri, source_type)
