from typing import List, Literal, Optional, Union, Dict, Any
from pydantic import BaseModel, Field

class OutputConfig(BaseModel):
    raw_dir: str
    canonical_path: str

# --- Wikipedia ---
class WikipediaDump(BaseModel):
    name: str
    file: str

class WikipediaConfig(BaseModel):
    enabled: bool = True
    mode: Literal["dump", "api"]
    dumps: List[WikipediaDump] = []
    output: OutputConfig

# --- Common Crawl ---
class CommonCrawlSubset(BaseModel):
    provider: str
    wet_paths: List[str]
    max_records: int
    domains_allowlist: Optional[List[str]] = None

class CommonCrawlConfig(BaseModel):
    enabled: bool = True
    mode: Literal["wet_subset", "warc_subset"]
    subset: CommonCrawlSubset
    output: OutputConfig

# --- Reddit ---
class RedditFilters(BaseModel):
    subreddits_allowlist: List[str]
    min_score: int
    keep_removed: bool

class RedditDump(BaseModel):
    file: str
    kind: str

class RedditConfig(BaseModel):
    enabled: bool = True
    mode: Literal["dump", "api"]
    dumps: List[RedditDump] = []
    filters: RedditFilters
    output: OutputConfig

# --- Global Config ---
class SourceConfig(BaseModel):
    """Container for all source configurations."""
    wikipedia: Optional[WikipediaConfig] = None
    common_crawl: Optional[CommonCrawlConfig] = None
    reddit: Optional[RedditConfig] = None

class IngestionConfig(BaseModel):
    run_id: str
    languages: List[str]
    sources: SourceConfig
