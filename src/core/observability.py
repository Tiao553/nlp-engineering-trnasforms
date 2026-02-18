import functools
import logging
import sys
import time
from typing import Any, Callable, Optional
from uuid import uuid4

import structlog
from structlog.typing import EventDict, WrappedLogger

from src.core.contracts import Diagnostics, ErrorLog, ProtocolResponse, RequestStatus

# Configure structlog
def configure_logging(log_level: str = "INFO", json_format: bool = True) -> None:
    """Configures structured logging for the application."""
    
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]

    if json_format:
        renderer = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer()

    structlog.configure(
        processors=shared_processors + [renderer],
        logger_factory=structlog.PrintLoggerFactory(),
        wrapper_class=structlog.make_filtering_bound_logger(getattr(logging, log_level.upper())),
        cache_logger_on_first_use=True,
    )

    # Wrap standard library logging
    logging.basicConfig(format="%(message)s", stream=sys.stdout, level=getattr(logging, log_level.upper()))


logger = structlog.get_logger()


def instrument(
    operation_name: Optional[str] = None,
    log_inputs: bool = False,
    log_outputs: bool = False,
) -> Callable:
    """Decorator to instrument functions with logging, timing, and error trapping.
    
    If the function returns a ProtocolResponse, it will inject diagnostics into it.
    If it raises an exception, it will catch it (if it's a critical entrypoint) or log it.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            request_id = uuid4()
            start_time = time.perf_counter()
            log = logger.bind(
                request_id=str(request_id),
                operation=operation_name or func.__name__,
                inputs=str(args) if log_inputs else "REDACTED",
            )
            
            try:
                log.info("operation_started")
                result = await func(*args, **kwargs)
                
                latency = time.perf_counter() - start_time
                log.info("operation_completed", latency_seconds=latency)
                
                # Auto-inject diagnostics if it's a ProtocolResponse
                if isinstance(result, ProtocolResponse):
                    result.diagnostics.latency_seconds = latency
                    result.diagnostics.request_id = request_id
                    # Here we would also add memory/cpu metrics if we had a profiler running
                
                return result
                
            except Exception as e:
                latency = time.perf_counter() - start_time
                log.error("operation_failed", error=str(e), latency_seconds=latency, exc_info=True)
                raise e  # Re-raise to let the caller handle it or use a safeguard wrapper

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            request_id = uuid4()
            start_time = time.perf_counter()
            log = logger.bind(
                request_id=str(request_id),
                operation=operation_name or func.__name__,
                inputs=str(args) if log_inputs else "REDACTED",
            )
            
            try:
                log.info("operation_started")
                result = func(*args, **kwargs)
                
                latency = time.perf_counter() - start_time
                log.info("operation_completed", latency_seconds=latency)
                
                if isinstance(result, ProtocolResponse):
                    result.diagnostics.latency_seconds = latency
                    result.diagnostics.request_id = request_id
                
                return result
                
            except Exception as e:
                latency = time.perf_counter() - start_time
                log.error("operation_failed", error=str(e), latency_seconds=latency, exc_info=True)
                raise e

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
        
    return decorator


# Import asyncio here to avoid circular dependencies in definition, 
# but it's needed for the check above.
import asyncio
