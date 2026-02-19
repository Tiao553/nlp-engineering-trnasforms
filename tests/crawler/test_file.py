import pytest
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock, patch, mock_open
from src.crawler.file import FileCrawler
from src.crawler.contracts import SourceType

class AsyncMockOpen:
    """Helper to mock aiofiles.open async context manager."""
    def __init__(self, read_data=""):
        self.read_data = read_data

    async def __aenter__(self):
        m = AsyncMock()
        m.read.return_value = self.read_data
        return m

    async def __aexit__(self, *args):
        pass

@pytest.fixture
def mock_pdf_reader():
    with patch("pypdf.PdfReader") as mock:
        yield mock

@pytest.fixture
def mock_tesseract():
    with patch("pytesseract.image_to_string") as mock:
        yield mock

@pytest.fixture
def file_crawler(tmp_path):
    return FileCrawler(root_dir=str(tmp_path))

@pytest.mark.asyncio
async def test_file_crawler_text_file(file_crawler, tmp_path):
    # Mock file existence and read
    test_file = tmp_path / "test.txt"
    test_file.touch()
    
    with patch("aiofiles.open", return_value=AsyncMockOpen("Hello File World")):
        doc = await file_crawler.process_uri(str(test_file), SourceType.FILE)
        
        assert doc.is_success
        assert "Hello File World" in doc.data.content
        assert doc.data.source_type == "file"

@pytest.mark.asyncio
async def test_file_crawler_pdf_native(file_crawler, mock_pdf_reader, tmp_path):
    test_file = tmp_path / "test.pdf"
    test_file.touch()
    
    # Mock PDF content
    page_mock = MagicMock()
    page_mock.extract_text.return_value = "This is a native PDF text content that is long enough."
    mock_pdf_reader.return_value.pages = [page_mock]
    
    doc = await file_crawler.process_uri(str(test_file), SourceType.PDF)
    
    assert doc.is_success
    assert "native PDF text" in doc.data.content
    mock_pdf_reader.assert_called_once()

@pytest.mark.asyncio
async def test_file_crawler_pdf_ocr_fallback(file_crawler, mock_pdf_reader, mock_tesseract, tmp_path):
    test_file = tmp_path / "scan.pdf"
    test_file.touch()
    
    # Mock Empty/Short Native PDF
    page_mock = MagicMock()
    page_mock.extract_text.return_value = "" # No text
    mock_pdf_reader.return_value.pages = [page_mock]
    
    # Mock OCR result
    mock_tesseract.return_value = "OCR Extracted Content"
    
    doc = await file_crawler.process_uri(str(test_file), SourceType.PDF)
    
    assert doc.is_success
    assert "OCR Extracted Content" in doc.data.content
    mock_tesseract.assert_called_once()

@pytest.mark.asyncio
async def test_file_crawler_directory_walk(file_crawler, tmp_path):
    # Setup dummy structure
    (tmp_path / "a.txt").touch()
    (tmp_path / "b.pdf").touch()
    (tmp_path / "ignore.jpg").touch()
    
    # Mock processing to avoid actual IO
    with patch.object(FileCrawler, 'process_uri', new_callable=AsyncMock) as mock_process:
        results = []
        async for res in file_crawler.run():
            results.append(res)
            
        # Should have called process_uri for a.txt and b.pdf
        assert mock_process.call_count == 2
        # Verify arguments
        call_args = [c[0][0] for c in mock_process.call_args_list]
        assert str(tmp_path / "a.txt") in call_args
        assert str(tmp_path / "b.pdf") in call_args
