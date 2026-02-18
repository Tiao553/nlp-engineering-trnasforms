from datetime import datetime, timezone
from enum import Enum
from typing import Any, Generic, Literal, Optional, TypeVar
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class BaseSchema(BaseModel):
    """Base Pydantic model with strict validation configuration."""
    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        arbitrary_types_allowed=False,  # Enforce strict types at boundaries
        extra="forbid",  # No unknown fields allowed
    )


class RequestStatus(str, Enum):
    SUCCESS = "success"
    PARTIAL_FAILURE = "partial_failure"
    CRITICAL_ERROR = "critical_error"


class ErrorLog(BaseSchema):
    """Structured error information."""
    exception_type: str = Field(..., description="Class name of the exception")
    message: str = Field(..., description="Error message string")
    traceback: Optional[str] = Field(None, description="Full traceback if available")
    is_retryable: bool = Field(False, description="Whether the operation can be safely retried")
    context: dict[str, Any] = Field(default_factory=dict, description="Additional context about the error")


class Diagnostics(BaseSchema):
    """Operational metrics for a request/operation."""
    request_id: UUID = Field(default_factory=uuid4, description="Unique trace ID for this operation")
    latency_seconds: float = Field(0.0, ge=0.0, description="Wall clock time in seconds")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="UTC timestamp of completion")
    
    # Resource Usage
    memory_peak_mb: Optional[float] = Field(None, ge=0.0, description="Peak memory usage in MB")
    cpu_percent: Optional[float] = Field(None, ge=0.0, description="Average CPU usage percentage")
    
    # Throughput Tracking (Data Engineering / Training)
    token_count: Optional[int] = Field(None, ge=0, description="Total tokens processed (e.g., words, subwords)")
    
    # Build Info
    git_sha: Optional[str] = Field(None, description="Git commit SHA of the running code")
    version: str = Field("0.1.0", description="SemVer version of the module")


class ProtocolResponse(BaseSchema, Generic[T]):
    """Standardized response wrapper for all public entrypoints."""
    status: RequestStatus = Field(..., description="High-level outcome status")
    data: Optional[T] = Field(None, description="Payload data if successful or partial")
    diagnostics: Diagnostics = Field(default_factory=Diagnostics, description="Operational metadata")
    error_log: Optional[ErrorLog] = Field(None, description="Error details if status is not success")

    @property
    def is_success(self) -> bool:
        return self.status == RequestStatus.SUCCESS
