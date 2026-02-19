import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock, patch
from omegaconf import OmegaConf

from src.ingestion.runner import IngestionRunner
from src.ingestion.contracts import IngestionConfig, SourceConfig, WikipediaConfig, OutputConfig

@pytest.fixture
def mock_config():
    return IngestionConfig(
        run_id="test_run",
        languages=["en"],
        sources=SourceConfig(
            wikipedia=WikipediaConfig(
                enabled=True,
                mode="dump",
                dumps=[{"name": "test_wiki", "file": "test.xml.bz2"}],
                output=OutputConfig(raw_dir="raw", canonical_path="out.jsonl")
            )
        )
    )

@pytest.mark.asyncio
async def test_runner_process_wikipedia(mock_config):
    runner = IngestionRunner(mock_config)
    
    # Mock Loader
    with patch("src.ingestion.runner.WikipediaLoader") as MockLoader:
        instance = MockLoader.return_value
        # Mock async iterator
        async def async_gen():
            yield MagicMock(doc_id="1")
        instance.load.return_value = async_gen()
        
        await runner.process_wikipedia()
        
        MockLoader.assert_called_once()
        instance.load.assert_called_with("test.xml.bz2")

@pytest.mark.asyncio
async def test_runner_full_run(mock_config):
    runner = IngestionRunner(mock_config)
    
    with patch.object(runner, 'process_wikipedia', new_callable=AsyncMock) as mock_wiki, \
         patch.object(runner, 'process_reddit', new_callable=AsyncMock) as mock_reddit, \
         patch.object(runner, 'process_common_crawl', new_callable=AsyncMock) as mock_cc:
        
        await runner.run()
        
        mock_wiki.assert_called_once()
        mock_reddit.assert_called_once()
        mock_cc.assert_called_once()
