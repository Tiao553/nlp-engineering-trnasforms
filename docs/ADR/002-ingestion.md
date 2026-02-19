# ADR 002: Ingestion & Crawler Architecture

**Date:** 2026-02-18
**Status:** ACCEPTED

## Context

We need to ingest textual data from diverse sources (Websites, PDFs, APIs, Local Files) to build a training corpus.
Challenges include:

- **Heterogeneity**: Different formats (HTML, PDF, JSON) need to be normalized.
- **Scale**: Potentially millions of documents (Wikipedia, Reddit, CommonCrawl).
- **Reliability**: Network failures, rate limits, and anti-bot measures.
- **Idempotency**: We must avoid re-processing the same source URL unless it changed.
- **Configurability**: Sources change frequently; we need a central config file.

## Decision

We will implement a **configuration-driven** ingestion system controlled by `configs/source.yaml`.
The system consists of two layers:

1. **Orchestrator (`src.ingestion`)**: Parses config and dispatches jobs.
2. **Crawler Engine (`src.crawler`)**: Handles low-level fetching, resilience, and normalization.

### 1. Configuration (`configs/source.yaml`)

We use a declarative YAML configuration to define:

- **Enabled Sources**: Toggle specific sources (Wikipedia, Reddit, Web) on/off.
- **Paths**: Locations of local dumps or output directories.
- **Filters**: Source-specific filters (e.g., Subreddits, Domains).
- **Runtime**: Execution run IDs and target languages.

This file is mapped to strict **Pydantic Models** (`src/ingestion/contracts.py`) to ensure type safety before execution.

### 1. Supported Sources

- **Wikipedia**: XML Dumps (`.xml.bz2`) for high-quality encyclopedic text.
- **Reddit**: Zstandard compressed JSON dumps (`.zst`) for conversational text.
- **CommonCrawl**: WET files (`.wet.gz`) for web-scale breadth.
- **Web/PDF**: Targeted crawling of specific domains and document sets.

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
- **HTML Parsing**: `beautifulsoup4` (Robust, lenient parsing).
- **Headless Browser (Future)**: `playwright` (for JS-heavy sites).
- **PDF Parsing**: `pypdf` (Native text) + `tesseract`/`paddleocr` (Fallback for scanned docs).
- **Rate Limiting**: `aiolimiter` (Token bucket algorithm).

### 4. Idempotency Strategy

- **Doc ID Generation**: `doc_id` will be a stable hash of the URI (and optionally content hash for modification detection).
- **State Management**: A lightweight local KV store (SQLite or generic JSONL) will track `doc_id` + `last_seen`. Crawlers check this before fetching.

## Options Considered

### A. PDF Extraction

| Option | Pros | Cons | Decision |
| :--- | :--- | :--- | :--- |
| **Native (`pypdf` / `pdfplumber`)** | Fast, lightweight, distinct characters. | Fails on scanned images. | **Primary** |
| **OCR (`tesseract` / `paddleocr`)** | Extract text from images/scans. | Slow, requires heavy deps, potential errors. | **Fallback** |
| **Commercial APIs (Textract)** | High accuracy, table extraction. | Expensive, privacy concerns. | Rejected |

**Strategy**: Attempt native extraction first. If text density is low (< 50 chars/page), trigger OCR pipeline.

### B. Web Extraction

| Option | Pros | Cons | Decision |
| :--- | :--- | :--- | :--- |
| **Static (`httpx` + `bs4`)** | Extremely fast (100s req/sec), low resource usage. | Cannot render JS-generated content. | **Primary** |
| **Headless (`selenium` / `playwright`)** | Renders full DOM, executes JS. | Slow (10x-100x slower), high RAM/CPU. | **Secondary** |
| **LLM-Based Extraction** | High accuracy parsing. | Very slow, expensive. | Rejected |

**Strategy**: Build the Foundation with `httpx` + `bs4`. If we encounter significant JS-blocked sources, we will implement a `PlaywrightCrawler` subclass later.

## Implementation Plan

### Phase 1: Core Infrastructure

1. **Contracts (`src/crawler/contracts.py`)**:
    - Define `CanonicalDocument` schema.
    - Define `SourceType` enum.
2. **Base Crawler (`src/crawler/base.py`)**:
    - Implement `BaseCrawler` abstract class.
    - Integrate `tenacity` for exponential backoff.
    - Integrate `aiolimiter` for rate limiting.
    - Implement `load_state`/`save_state` for JSONL checkpointing.

### Phase 2: Web Crawler Implementation

1. **Web Fetcher (`src/crawler/web.py`)**:
    - Implement `WebCrawler` inheriting from `BaseCrawler`.
    - Use `httpx.AsyncClient` with HTTP/2 enabled.
    - Implement user-agent rotation middleware.
2. **HTML Extraction**:
    - Use `BeautifulSoup` to strip script/style tags.
    - Extract metadata (title, meta description).

### Phase 3: File & PDF Crawler Implementation

1. **File Walker (`src/crawler/file.py`)**:
    - Implement `FileCrawler` to recursively walk directories.
    - Support `.txt`, `.md`, `.pdf` extensions.
2. **PDF Extraction Strategy**:
    - **Tier 1 (Native)**: Try `pypdf` to extract text.
    - **Tier 2 (OCR Fallback)**: If text length < 50 chars, use `pytesseract` (wrapper for Tesseract binary) to convert page images to text.
    - Use `Pillow` to rasterize PDF pages for OCR.

## Consequences

### Positive

- **Decoupling**: Downstream consumers (Cleaners) only need to know `CanonicalDocument`, never source specifics.
- **Memory Efficiency**: Streaming iterators prevent loading entire datasets into RAM.
- **Recoverability**: Checkpointing allows stopping and resuming long crawls.

### Negative

- **Complexity**: Async generators and state management add overhead compared to simple scripts.
- **Normalization Loss**: Converting complex PDF layouts to linear text inevitably loses some structure.
