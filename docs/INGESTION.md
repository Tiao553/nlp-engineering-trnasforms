# 🏗️ Ingestion Architecture

The `src.ingestion` module orchestrates the massive intake of data from defined sources. It sits above the `src.crawler` layer and manages **Bulk Ingestion** from dumps and **Targeted Crawling**.

## 🧩 Orchestration Flow

The `IngestionRunner` reads `configs/source.yaml`, instantiates the appropriate **Loaders** or **Crawlers**, and executes them concurrently using `asyncio`.

```mermaid
graph TD
    Config[configs/source.yaml] -->|Hydra| Runner[IngestionRunner]
    
    subgraph "Ingestion Runner"
        Runner -->|Dispatch| Wiki[WikipediaLoader]
        Runner -->|Dispatch| Reddit[RedditLoader]
        Runner -->|Dispatch| CC[CommonCrawlLoader]
        Runner -->|Dispatch| Web[WebCrawler]
    end

    subgraph "Data Sources"
        Wiki -->|Read| WikiDump[.xml.bz2]
        Reddit -->|Read| RedditDump[.zst]
        CC -->|Read| CCDump[.wet.gz]
        Web -->|HTTP/2| Internet[Live Websites]
    end

    Wiki & Reddit & CC & Web -->|Stream| Doc[CanonicalDocument]
```

## ⚙️ Configuration (`src/ingestion/contracts.py`)

We use strict Pydantic models to validate `source.yaml`. This ensures that misconfigurations fail fast before any heavy processing begins.

```mermaid
classDiagram
    class IngestionConfig {
        +str run_id
        +List[str] languages
        +SourceConfig sources
    }
    class SourceConfig {
        +WikipediaConfig wikipedia
        +RedditConfig reddit
        +CommonCrawlConfig common_crawl
    }
    class OutputConfig {
        +str raw_dir
        +str canonical_path
    }

    IngestionConfig *-- SourceConfig
    SourceConfig *-- WikipediaConfig
    SourceConfig *-- RedditConfig
```

## 📦 Loaders

Loaders are optimized definitions for iterating over massive compressed files without decompressing them entirely into memory.

| Loader | File Type | Library | Strategy |
| :--- | :--- | :--- | :--- |
| **WikipediaLoader** | `.xml.bz2` | `bz2` | XML Stream Parsing (iterative) |
| **RedditLoader** | `.zst` | `zstandard` | Stream Decompression + JSONL Line Parsing |
| **CommonCrawlLoader** | `.wet.gz` | `gzip` | WET Record Splitting |

## 🚀 Usage

```bash
# Run with default config
python src/ingestion/runner.py

# Override specific source
python src/ingestion/runner.py sources.wikipedia.enabled=false
```
