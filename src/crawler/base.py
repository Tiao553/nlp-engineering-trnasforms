import logging
import abc
import asyncio
import hashlib
from typing import AsyncIterator, Optional, Set, Any

import aiofiles
from aiolimiter import AsyncLimiter
from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.crawler.contracts import CanonicalDocument, SourceType
from src.core.contracts import ProtocolResponse, RequestStatus, ErrorLog
from src.core.observability import logger, instrument


class BaseCrawler(abc.ABC):
    """Abstract base crawler with built-in resilience and state management."""

    def __init__(
        self,
        rate_limit: float = 1.0,  # Requests per second
        checkpoint_file: str = "crawler_state.jsonl",
        max_retries: int = 3,
    ):
        self.limiter = AsyncLimiter(max_rate=rate_limit, time_period=1.0)
        self.checkpoint_file = checkpoint_file
        self.max_retries = max_retries
        self._seen_ids: Set[str] = set()

    async def load_state(self) -> None:
        """Loads processed doc_ids from the checkpoint file."""
        try:
            async with aiofiles.open(self.checkpoint_file, mode="r") as f:
                async for line in f:
                    if line.strip():
                        self._seen_ids.add(line.strip())
            logger.info("state_loaded", count=len(self._seen_ids), file=self.checkpoint_file)
        except FileNotFoundError:
            logger.info("no_checkpoint_found", file=self.checkpoint_file)

    async def save_state(self, doc_id: str) -> None:
        """Appends a doc_id to the checkpoint file."""
        async with aiofiles.open(self.checkpoint_file, mode="a") as f:
            await f.write(f"{doc_id}\n")
        self._seen_ids.add(doc_id)

    def generate_doc_id(self, uri: str) -> str:
        """Generates a specialized deterministic ID for the document."""
        return hashlib.sha256(uri.encode("utf-8")).hexdigest()

    @abc.abstractmethod
    async def fetch(self, uri: str) -> Any:
        """Raw fetch logic (HTTP GET, File Read, etc)."""
        pass

    @abc.abstractmethod
    async def extract(self, raw_content: Any, uri: str) -> str:
        """Extracts text from raw content."""
        pass

    @abc.abstractmethod
    async def normalize(self, text: str) -> str:
        """Basic normalization (whitespace, encoding)."""
        pass

    async def process_uri(self, uri: str, source_type: SourceType) -> ProtocolResponse[CanonicalDocument]:
        """Orchestrates the fetch -> extract -> normalize pipeline for a single URI."""
        doc_id = self.generate_doc_id(uri)
        
        if doc_id in self._seen_ids:
            return ProtocolResponse(
                status=RequestStatus.SUCCESS,
                data=None, # Signal skipped
                diagnostics={"skipped": True, "reason": "already_seen"}
            )

        # Retry logic wrapper
        @retry(
            stop=stop_after_attempt(self.max_retries),
            wait=wait_exponential(multiplier=1, min=2, max=10),
            retry=retry_if_exception_type(Exception),
            before_sleep=before_sleep_log(logger, logging.WARNING),
            reraise=True
        )
        async def _reliable_fetch():
            async with self.limiter:
                return await self.fetch(uri)

        try:
            raw = await _reliable_fetch()
            text = await self.extract(raw, uri)
            clean_text = await self.normalize(text)
            
            doc = CanonicalDocument(
                doc_id=doc_id,
                source_type=source_type,
                uri=uri,
                content=clean_text,
                meta={"raw_len": len(str(raw))}
            )
            
            await self.save_state(doc_id)
            
            return ProtocolResponse(
                status=RequestStatus.SUCCESS,
                data=doc
            )
            
        except Exception as e:
            logger.error("crawl_failed", uri=uri, error=str(e))
            return ProtocolResponse(
                status=RequestStatus.PARTIAL_FAILURE,
                error_log=ErrorLog(exception_type=type(e).__name__, message=str(e))
            )

    async def run(self, uris: list[str], source_type: SourceType) -> AsyncIterator[ProtocolResponse[CanonicalDocument]]:
        """Main entrypoint: Yields results for a batch of URIs."""
        await self.load_state()
        for uri in uris:
            yield await self.process_uri(uri, source_type)
