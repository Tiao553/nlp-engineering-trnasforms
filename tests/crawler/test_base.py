import pytest
import asyncio
import os
from unittest.mock import MagicMock, AsyncMock, patch
from src.crawler.base import BaseCrawler
from src.crawler.contracts import SourceType, CanonicalDocument

class MockCrawler(BaseCrawler):
    """Concrete implementation for testing purposes."""
    async def fetch(self, uri: str):
        if "fail" in uri:
            raise ValueError("Simulated Failure")
        return "raw_content"

    async def extract(self, raw_content, uri):
        return "extracted_text"

    async def normalize(self, text):
        return text.strip()

@pytest.mark.asyncio
async def test_crawler_doc_id_generation():
    crawler = MockCrawler()
    doc_id = crawler.generate_doc_id("http://example.com")
    assert isinstance(doc_id, str)
    assert len(doc_id) == 64 # SHA256

@pytest.mark.asyncio
async def test_crawler_checkpointing(tmp_path):
    state_file = tmp_path / "crawler_state.jsonl"
    crawler = MockCrawler(checkpoint_file=str(state_file))
    
    # Save some state
    await crawler.save_state("abc")
    await crawler.save_state("def")
    
    # Reload in a new instance
    crawler2 = MockCrawler(checkpoint_file=str(state_file))
    await crawler2.load_state()
    
    assert "abc" in crawler2._seen_ids
    assert "def" in crawler2._seen_ids
    assert "ghi" not in crawler2._seen_ids

@pytest.mark.asyncio
async def test_crawler_run_flow(tmp_path):
    state_file = tmp_path / "state.jsonl"
    crawler = MockCrawler(checkpoint_file=str(state_file))
    
    uris = ["http://a.com", "http://b.com"]
    results = []
    async for result in crawler.run(uris, SourceType.WEB):
        results.append(result)
        
    assert len(results) == 2
    assert results[0].is_success
    assert results[0].data.content == "extracted_text"
    
    # Check that they were saved to state
    await crawler.load_state() # implementation updates _seen_ids in run, but let's verify file
    assert len(crawler._seen_ids) == 2

@pytest.mark.asyncio
async def test_crawler_retries():
    crawler = MockCrawler(max_retries=2)
    
    # Should fail and return error log
    results = []
    async for result in crawler.run(["http://fail.com"], SourceType.WEB):
        results.append(result)
        
    assert len(results) == 1
    assert not results[0].is_success
    assert results[0].status == "partial_failure"
    assert "Simulated Failure" in results[0].error_log.message
