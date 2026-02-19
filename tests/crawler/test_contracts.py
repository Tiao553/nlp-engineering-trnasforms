import pytest
from pydantic import ValidationError
from src.crawler.contracts import CanonicalDocument, SourceType

def test_canonical_document_creation():
    doc = CanonicalDocument(
        doc_id="123",
        source_type=SourceType.WEB,
        uri="http://example.com",
        content="Hello World"
    )
    assert doc.doc_id == "123"
    assert doc.source_type == "web"
    assert doc.timestamp is not None
    assert doc.meta == {}

def test_canonical_document_validation():
    with pytest.raises(ValidationError):
        CanonicalDocument(
            doc_id="123",
            source_type="invalid_type", # Should fail
            uri="http://example.com",
            content="text"
        )
