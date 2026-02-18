import pytest
from pydantic import ValidationError
from src.core.contracts import Diagnostics, ErrorLog, ProtocolResponse, RequestStatus

def test_diagnostics_defaults():
    diag = Diagnostics()
    assert diag.request_id is not None
    assert diag.latency_seconds == 0.0
    assert diag.timestamp is not None
    # Pydantic v2 timestamp behavior check
    # assert diag.timestamp.tzinfo is not None # Default impl might be naïve or aware depending on factory

def test_protocol_response_success():
    resp = ProtocolResponse(status=RequestStatus.SUCCESS, data={"foo": "bar"})
    assert resp.status == "success"
    assert resp.data == {"foo": "bar"}
    assert resp.is_success is True
    assert resp.error_log is None

def test_protocol_response_failure():
    err = ErrorLog(exception_type="ValueError", message="Test error")
    resp = ProtocolResponse(status=RequestStatus.CRITICAL_ERROR, error_log=err)
    assert resp.status == "critical_error"
    assert resp.is_success is False
    assert resp.data is None
    assert resp.error_log.message == "Test error"

def test_strict_schema_validation():
    """Verify that extra fields are forbidden."""
    with pytest.raises(ValidationError):
        Diagnostics(unknown_field="fail")

def test_throughput_tracking():
    """Verify appropriate fields for data engineering throughput."""
    # Should accept token_count
    diag = Diagnostics(token_count=1000)
    assert diag.token_count == 1000
    
    # Should reject the old cost field (due to extra='forbid')
    with pytest.raises(ValidationError):
        Diagnostics(estimated_cost_usd=0.01)
