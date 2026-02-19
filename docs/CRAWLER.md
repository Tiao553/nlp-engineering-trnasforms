# 🕷️ Crawler Infrastructure

The `src.crawler` module provides the low-level machinery for fetching and normalizing content from singular URIs (URLs or File Paths).

# 🕷️ Crawler Architecture

The `src.crawler` module is the high-performance engine responsible for fetching, validating, and extracting text from raw sources. It is designed to be **resilient**, **polite**, and **stateful**.

## 🏗️ Core Design Principles

We use a **Template Method** pattern in `BaseCrawler` to enforce a standard lifecycle for every URL processed:

1. **Check State**: Has this `doc_id` been seen? (Idempotency)
2. **Acquire Leaky Bucket**: Rate Check (`aiolimiter`).
3. **Fetch**: Implementation-specific retrieval (HTTP GET, File Read).
4. **Extract**: Parse raw bytes into text (BS4, PDF Reader).
5. **Normalize**: Standardize whitespace and encoding.
6. **Update State**: Mark `doc_id` as seen (Checkpointing).

```mermaid
sequenceDiagram
    participant Runner
    participant BaseCrawler
    participant Implementation (Web/File)
    participant State (Checkpoint)
    
    Runner->>BaseCrawler: run(uris)
    loop Every URI
        BaseCrawler->>State: check(doc_id)
        alt Seen
            BaseCrawler-->>Runner: Skip
        else New
            BaseCrawler->>BaseCrawler: RateLimit wait()
            BaseCrawler->>Implementation: fetch(uri)
            Implementation-->>BaseCrawler: raw_content
            BaseCrawler->>Implementation: extract(raw)
            Implementation-->>BaseCrawler: text
            BaseCrawler->>Implementation: normalize(text)
            Implementation-->>BaseCrawler: clean_text
            BaseCrawler->>State: save(doc_id)
            BaseCrawler-->>Runner: CanonicalDocument
        end
    end
```

### 🛡️ Resilience & Reliability

- **Exponential Backoff**: We use `tenacity` to retry transient network errors (500s, timeouts).
- **Jitter**: Random sleep added to retries to prevent "thundering herd" on target servers.
- **Rate Limiting**: `aiolimiter` ensures we never exceed $N$ requests/second compliance.
- **Crash Recovery**: The JSONL checkpoint file allows the crawler to resume exactly where it left off after a crash.

## 📄 File Crawler Strategy (PDF/OCR)

The `FileCrawler` implements a **Dual-Mode** extraction strategy to handle both digital-native PDFs and scanned documents.

```mermaid
graph TD
    Start[Input File] --> Check{Extension?}
    Check -->|.txt/.md| Read[Simple Read]
    Check -->|.pdf| Native[Try pypdf Native]
    
    Native --> CheckLen{Text Length < 50?}
    CheckLen -->|No| Done[Return Text]
    CheckLen -->|Yes| OCR[Trigger OCR Fallback]
    
    OCR --> Raster[Pillow Rasterize]
    Raster --> Tesseract[pytesseract]
    Tesseract --> Done
```

## 🌐 Web Crawler Features

- **HTTP/2**: Uses `httpx` with `http2=True` for performance.
- **User-Agent Rotation**: Randomizes headers to reduce blocking.
- **HTML Cleaning**: `BeautifulSoup` removes `<script>`, `<style>`, `<nav>`, `<footer>` to extract only relevant text.

## 🛠️ Usage

```python
from src.crawler import WebCrawler, SourceType

crawler = WebCrawler()
async for doc in crawler.run(["https://example.com"], SourceType.WEB):
    print(doc.content)
```
