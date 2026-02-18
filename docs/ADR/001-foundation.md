# ADR 001: Foundation Architecture

**Date:** 2026-02-18
**Status:** ACCEPTED

## Context

We are building a scalable, resilient NLP Data Engineering Pipeline to ingest, process, and train models on large datasets. The project requires a solid foundation to support:
-   **Heterogeneous Ingestion:** Managing diverse data sources (Web, PDF, APIs) with varying stability.
-   **Data Quality:** Strict schema validation and lineage tracking.
-   **Observability:** Clear visibility into pipeline performance, costs (LLM/API), and errors.
-   **Maintainability:** A clear modular structure that allows team scaling.

We need to establish the core architectural patterns, library choices, and coding standards *before* implementing business logic (ingestion/cleaning).

## Decision

We will adopt a **Modular, Contract-First Architecture** emphasizing stability, observability, and strict typing.

### 1. Module Structure (The "6-Block" Pattern)

Each major component (Crawler, Parser, Cleaner, etc.) will follow a strict internal structure:
-   `contracts.py`: Pydantic v2 schemas defining Inputs, Outputs, and pure data structures. No logic.
-   `engine.py`: Stateless, dependency-injected core logic. Pure functions where possible.
-   `observability.py`: Instrumentation, metrics, and logging decorators specific to the domain.
-   `tests/`: dedicated unit and property-based tests.

### 2. Core Technology Stack

-   **Language:** Python 3.11+ (Leveraging modern typing features and performance).
-   **Data Validation:** `pydantic>=2.0` (Strict mode). All data entering or leaving a boundary MUST be validated.
-   **Configuration:** `hydra` + `omegaconf` for hierarchical config, validated against Pydantic schemas at runtime.
-   **Data Processing:** `polars` for high-performance, memory-efficient tabular data processing (replacing Pandas for heavy lifting).
-   **Concurrency:** `asyncio` native. All I/O (Network/DB) must be async.
-   **Resilience:** `tenacity` for retries with exponential backoff and jitter.

### 3. Observability & Logging

-   **Structured Logging:** JSON-formatted logs using `structlog` or `json-logging`. No `print()` statements.
-   **Standard Context:** Every log entry must include `request_id`, `component`, and `timestamp`.
-   **Cost Tracking:** Explicit tracking of Token usage and estimated USD costs for LLM/API calls.

### 4. Interface Protocol

public entry points must return a standardized wrapper:
```python
class ProtocolResponse(BaseModel):
    status: Literal["success", "partial_failure", "critical_error"]
    data: Optional[T]
    diagnostics: Diagnostics  # latency, cost, git_sha
    error_log: Optional[ErrorLog]
```
This ensures upstream systems (Airflow, Orchestrators) can reliably parse results without trying to pattern-match exceptions.

### 5. Development Standards

-   **Type Hints:** 100% coverage required. Checked via `mypy`.
-   **Docstrings:** Google-style or MumPy-style, must be kept in sync with code.
-   **Testing:** `pytest` for runner. `hypothesis` for property-based testing of schemas and contracts.

## Consequences

### Positive
-   **Predictability:** The strict structure makes it easy to navigate any module.
-   **Robustness:** "Contract-first" design prevents data drift and silent failures.
-   **Scalability:** Async and Polars ensure we can handle datasets larger than memory or high-throughput I/O.
-   **Debuggability:** Standardized diagnostics and JSON logs allow easy integration with aggregation tools (Datadog/CloudWatch/Loki).

### Negative
-   **Verbosity:** Requires defining schemas for everything, which can feel slower than "scripting".
-   **Learning Curve:** Requires familiarity with Pydantic v2, AsyncIO, and Dependency Injection patterns.
