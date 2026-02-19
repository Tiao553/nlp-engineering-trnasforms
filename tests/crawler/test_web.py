import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from src.crawler.web import WebCrawler
from src.crawler.contracts import SourceType

@pytest.fixture
async def web_crawler():
    crawler = WebCrawler()
    yield crawler
    await crawler.close()

@pytest.mark.asyncio
async def test_web_crawler_fetch_and_extract():
    html_content = """
    <html>
        <head><title>Test Page</title></head>
        <body>
            <script>console.log('remove me');</script>
            <div id="content">
                Hello   World!
                <br>
                This is a test.
            </div>
            <style>body { color: red; }</style>
        </body>
    </html>
    """
    
    mock_response = MagicMock()
    mock_response.text = html_content
    mock_response.status_code = 200
    mock_response.raise_for_status = MagicMock()
    
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        
        crawler = WebCrawler()
        # We test internal methods or the full run?
        # Let's test specific methods first
        
        # Test fetch
        resp = await crawler.fetch("http://example.com")
        assert resp == mock_response
        mock_get.assert_called_once()
        args, kwargs = mock_get.call_args
        assert "User-Agent" in kwargs["headers"]
        
        # Test extract
        text = await crawler.extract(resp, "http://example.com")
        assert "console.log" not in text
        assert "body {" not in text
        assert "Hello World!" in " ".join(text.split()) # Basic check
        
        # Test normalize
        clean = await crawler.normalize(text)
        assert "Hello World!" in clean
        assert "This is a test." in clean
        assert "\n" in clean # Should preserve structural newlines?
        
        await crawler.close()

@pytest.mark.asyncio
async def test_web_crawler_integration_flow(tmp_path):
    # Mocking the network flow within run()
    mock_response = MagicMock()
    mock_response.text = "<html><body><h1>Real Data</h1></body></html>"
    mock_response.status_code = 200
    
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        
        crawler = WebCrawler(checkpoint_file=str(tmp_path / "web_state.jsonl"))
        results = []
        async for res in crawler.run(["http://site.com"], SourceType.WEB):
            results.append(res)
            
        assert len(results) == 1
        assert results[0].is_success
        assert "Real Data" in results[0].data.content
