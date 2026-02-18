# 🏗️ Foundation Core (`src.core`)

The `src.core` module provides the shared infrastructure for the entire NLP pipeline. It enforces:

1. **Strict Contracts**: All data entering/leaving components is validated via Pydantic v2.
2. **Structured Observability**: Logs are JSON-formatted with request tracing and metrics.
3. **Standardized Protocol**: All public API methods return a `ProtocolResponse` wrapper.

---

## 📦 Key Components

### 1. Contracts (`src.core.contracts`)

Defines the data structures and the communication protocol.

#### `ProtocolResponse`

A generic wrapper that ensures consistent API surfaces.

```python
from src.core.contracts import ProtocolResponse, RequestStatus

def my_api() -> ProtocolResponse[dict]:
    return ProtocolResponse(
        status=RequestStatus.SUCCESS,
        data={"result": 42}
    )
```

#### `Diagnostics`

Automatically captures operational metadata:

- `request_id` (UUID)
- `latency_seconds`
- `token_count` (Throughput tracking)
- `memory_peak_mb`

### 2. Observability (`src.core.observability`)

Provides the `@instrument` decorator and logger configuration.

```python
from src.core.observability import instrument, logger

@instrument(operation_name="process_document")
def process(doc_id: str):
    logger.info("processing_started", doc_id=doc_id)
    # ... logic ...
```

**Features:**

- **Tracing**: Injects a unique `request_id` into the logger context.
- **Metrics**: Measures wall-clock latency.
- **Error Handling**: Catches exceptions and logs them with stack traces (if configured).

### 3. Engine (`src.core.engine`)

Manages application lifecycle and configuration.

```python
from src.core.engine import BootstrapEngine

# Initialize configuration (Hydra) and Logging
cfg = BootstrapEngine.initialize(config_name="config")
print(cfg.env)  # Access Hydra config
```

---

## 🛠️ Usage Guidelines

1. **Always Import from Core**: Do not re-implement logging or configuration parsing in submodules.
2. **Return ProtocolResponse**: Public entrypoints in `src.crawler`, `src.parser`, etc., MUST return `ProtocolResponse`.
3. **Use Pydantic**: All data classes must inherit from `src.core.contracts.BaseSchema`.

---

## 🧪 Testing

The core module is tested in `tests/core`. Run specific tests with:

```bash
python3 -m pytest tests/core
```
