import random
from typing import Any

import httpx
from bs4 import BeautifulSoup

from src.crawler.base import BaseCrawler
from src.core.observability import logger

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
]

class WebCrawler(BaseCrawler):
    """Crawler for fetching and processing web pages."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # We use a single client for connection pooling, but we rotate headers per request if needed
        # Actually httpx.AsyncClient is best used as a context manager or persistent object
        self.client = httpx.AsyncClient(http2=True, follow_redirects=True, timeout=10.0)

    async def close(self):
        await self.client.aclose()

    async def fetch(self, uri: str) -> httpx.Response:
        """Fetches the URL using httpx with a random User-Agent."""
        headers = {"User-Agent": random.choice(USER_AGENTS)}
        logger.debug("fetching_url", uri=uri, user_agent=headers["User-Agent"])
        
        response = await self.client.get(uri, headers=headers)
        response.raise_for_status()
        return response

    async def extract(self, raw_content: httpx.Response, uri: str) -> str:
        """Extracts text from the HTML response."""
        # Use 'html.parser' or 'lxml' if installed. we stick to default for now or explicit 'html.parser'
        soup = BeautifulSoup(raw_content.text, "html.parser")
        
        # Remove scripts and styles
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.extract()
            
        # Get text
        text = soup.get_text()
        return text

    async def normalize(self, text: str) -> str:
        """Normalizes whitespace."""
        # Collapse multiple spaces within lines, preserve newlines
        lines = (line.strip() for line in text.splitlines())
        # Filter empty lines and collapse internal whitespace
        clean_lines = []
        for line in lines:
            if line:
                clean_lines.append(" ".join(line.split()))
        return "\n".join(clean_lines)
