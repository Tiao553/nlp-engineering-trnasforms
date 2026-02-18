import asyncio
import pytest
from src.core.observability import instrument
from src.core.contracts import ProtocolResponse, RequestStatus

@instrument(operation_name="test_sync_op")
def sync_operation(x: int) -> int:
    return x * 2

@instrument(operation_name="test_async_op")
async def async_operation(x: int) -> int:
    await asyncio.sleep(0.01)
    return x * 2

@instrument(operation_name="test_protocol_op")
def protocol_operation() -> ProtocolResponse[str]:
    return ProtocolResponse(status=RequestStatus.SUCCESS, data="ok")

def test_instrument_sync():
    result = sync_operation(10)
    assert result == 20

@pytest.mark.asyncio
async def test_instrument_async():
    result = await async_operation(10)
    assert result == 20

def test_instrument_injects_diagnostics():
    resp = protocol_operation()
    assert resp.status == "success"
    # Decorator should have injected latency
    assert resp.diagnostics.latency_seconds > 0.0
    assert resp.diagnostics.request_id is not None
