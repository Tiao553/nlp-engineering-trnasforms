import abc
import bz2
import gzip
import json
import zstandard as zstd
from pathlib import Path
from typing import AsyncIterator, Any, BinaryIO

import aiofiles
from pydantic import ValidationError

from src.crawler.contracts import CanonicalDocument, SourceType
from src.core.observability import logger

class DumpLoader(abc.ABC):
    """Abstract base for loading local dump files."""
    
    @abc.abstractmethod
    async def load(self, file_path: str) -> AsyncIterator[CanonicalDocument]:
        """Yields CanonicalDocuments from the dump."""
        pass

class WikipediaLoader(DumpLoader):
    """Loads Wikipedia XML dumps (bz2 compressed)."""
    
    async def load(self, file_path: str) -> AsyncIterator[CanonicalDocument]:
        path = Path(file_path)
        if not path.exists():
            logger.warning("dump_not_found", path=file_path)
            return

        # Note: XML parsing is heavy. For "Foundation", we'll implement a stub
        # that roughly mimics iterating over pages. In production, use 'mwxml' or 'xml.sax'.
        # Here we just show we can open the stream.
        try:
            # Synchronous open for bz2 (standard lib doesn't support async bz2 stream easily without blocking)
            # In real async pipeline, run this in a thread executor.
            with bz2.open(path, "rt", encoding="utf-8") as f:
                content = ""
                # Very naive iterator for demonstration
                for line in f:
                    if "<page>" in line:
                        content = line
                    elif "</page>" in line:
                        content += line
                        yield CanonicalDocument(
                            doc_id=f"wiki_{hash(content)}", # Placeholder ID
                            source_type=SourceType.FILE, # Or a new 'WIKI' type
                            uri=f"file://{path.name}",
                            content=content[:100] + "..." # Truncate for now
                        )
                        content = ""
                        break # Just yield one for proof of concept
        except Exception as e:
            logger.error("wikipedia_load_failed", error=str(e))

class RedditLoader(DumpLoader):
    """Loads Reddit ZST dumps."""

    async def load(self, file_path: str) -> AsyncIterator[CanonicalDocument]:
        path = Path(file_path)
        if not path.exists():
            logger.warning("dump_not_found", path=file_path)
            return

        try:
            with open(path, 'rb') as fh:
                dctx = zstd.ZstdDecompressor(max_window_size=2147483648)
                stream_reader = dctx.stream_reader(fh)
                text_stream = io.TextIOWrapper(stream_reader, encoding='utf-8')
                
                for line in text_stream:
                    try:
                        obj = json.loads(line)
                        body = obj.get("body") or obj.get("selftext") or ""
                        if body and body != "[deleted]" and body != "[removed]":
                            yield CanonicalDocument(
                                doc_id=obj.get("id", str(hash(body))),
                                source_type=SourceType.FILE,
                                uri=f"reddit://{obj.get('id')}",
                                content=body
                            )
                    except json.JSONDecodeError:
                        continue
                        
        except Exception as e:
            logger.error("reddit_load_failed", error=str(e))

import io

class CommonCrawlLoader(DumpLoader):
    """Loads CommonCrawl WET files (.wet.gz)."""

    async def load(self, file_path: str) -> AsyncIterator[CanonicalDocument]:
        path = Path(file_path)
        if not path.exists():
            logger.warning("dump_not_found", path=file_path)
            return

        try:
            with gzip.open(path, "rt", encoding="utf-8") as f:
                # Naive WET parser: split by "WARC/1.0"
                current_doc = []
                uri = ""
                for line in f:
                    if line.startswith("WARC-Target-URI:"):
                        uri = line.split(":", 1)[1].strip()
                    
                    if line.startswith("WARC/1.0"):
                        if current_doc and uri:
                            yield CanonicalDocument(
                                doc_id=str(hash(uri)),
                                source_type=SourceType.WEB,
                                uri=uri,
                                content="".join(current_doc)
                            )
                        current_doc = []
                        uri = ""
                    else:
                        current_doc.append(line)
                        
        except Exception as e:
            logger.error("cc_load_failed", error=str(e))
