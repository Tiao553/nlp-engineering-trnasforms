from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Literal, Optional

from pydantic import Field

from src.core.contracts import BaseSchema


class SourceType(str, Enum):
    WEB = "web"
    PDF = "pdf"
    API = "api"
    FILE = "file"


class CanonicalDocument(BaseSchema):
    """Standardized document schema for all ingested content."""
    doc_id: str = Field(..., description="Deterministic hash of the content/uri")
    source_type: SourceType = Field(..., description="Origin type of the document")
    uri: str = Field(..., description="Source URI or file path")
    content: str = Field(..., description="Raw extracted text content")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp of ingestion (when we saw it)"
    )
    meta: Dict[str, Any] = Field(
        default_factory=dict, 
        description="Source-specific metadata (headers, file size, status codes)"
    )
