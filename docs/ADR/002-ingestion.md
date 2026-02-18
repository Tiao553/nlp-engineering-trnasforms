# ADR 002: Ingestion Architecture

**Date:** 2026-02-18
**Status:** PROPOSED

## Context

We need to ingest textual data from diverse sources (Websites, PDFs, APIs, Local Files) to build a training corpus.
Challenges include:

- **Heterogeneity**: Different formats (HTML, PDF, JSON) need to be normalized.
- **Scale**: Potentially millions of documents.
- **Reliability**: Network failures, rate limits, and anti-bot measures.
- **Idempotency**: We must avoid re-processing the same source URL unless it changed.

## Decision

We will implement a **Streaming, Contract-Based Crawler** infrastructure.

### 1. Canonical Document Schema

All crawlers must output a standardized `CanonicalDocument` object. This creates a uniform interface for downstream Cleaning and Dedup steps.

```python
class CanonicalDocument(BaseSchema):
    doc_id: str  # Deterministic hash (e.g., sha256(url))
    source_type: Literal["web", "pdf", "api", "file"]
    uri: str
    content: str  # Raw extracted text
    timestamp: datetime
    meta: Dict[str, Any]  # Source-specific metadata (headers, file size)
```

### 2. BaseCrawler Abstraction

We will create an abstract `BaseCrawler` class in `src.crawler.base` that enforces:

- `async def crawl() -> AsyncIterator[ProtocolResponse[CanonicalDocument]]`: Streaming Output.
- **Checkpointing**: Built-in creation of `state` files to track processed URIs.
- **Resilience**: Integrated `tenacity` retries for network calls.

### 3. Technology Stack

- **HTTP Client**: `httpx` (Fully async, HTTP/2 support).
- **HTML Parsing**: `beautifulsoup4` (Robust, lenient parsing) or `selectolax` (if performance becomes a bottleneck).
- **PDF Parsing**: `pypdf` or `pdfplumber`.
- **Rate Limiting**: `aiolimiter` (Token bucket algorithm).

### 4. Idempotency Strategy

- **Doc ID Generation**: `doc_id` will be a stable hash of the URI (and optionally content hash for modification detection).
- **State Management**: A lightweight local KV store (SQLite or generic JSONL) will track `doc_id` + `last_seen`. Crawlers check this before fetching.

## implementation Plan

1. **Contracts**: Define `CanonicalDocument` in `src/crawler/contracts.py`.
2. **Base Class**: Implement `BaseCrawler` in `src/crawler/base.py` with:
    - Abstract methods: `fetch`, `extract`, `normalize`.
    - Concrete method: `run` (orchestrates the flow).
3. **Implementations**:
    - `WebCrawler`: Generic HTML scraper.
    - `FileCrawler`: Local directory walker (PDF/Txt).

## Consequences

### Positive

- **Decoupling**: Downstream consumers (Cleaners) only need to know `CanonicalDocument`, never source specifics.
- **Memory Efficiency**: Streaming iterators prevent loading entire datasets into RAM.
- **Recoverability**: Checkpointing allows stopping and resuming long crawls.

### Negative

- **Complexity**: Async generators and state management add overhead compared to simple scripts.
- **Normalization Loss**: Converting complex PDF layouts to linear text inevitably loses some structure.
