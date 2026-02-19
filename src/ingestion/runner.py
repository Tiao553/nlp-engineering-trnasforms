import asyncio
import hydra
from omegaconf import DictConfig, OmegaConf
from typing import List

from src.ingestion.contracts import IngestionConfig
from src.ingestion.loaders import WikipediaLoader, RedditLoader, CommonCrawlLoader
from src.crawler.contracts import CanonicalDocument
from src.core.observability import logger, configure_logging

class IngestionRunner:
    def __init__(self, cfg: IngestionConfig):
        self.cfg = cfg

    async def process_wikipedia(self):
        if not self.cfg.sources.wikipedia or not self.cfg.sources.wikipedia.enabled:
            return
            
        logger.info("starting_wikipedia_ingestion")
        loader = WikipediaLoader()
        for dump in self.cfg.sources.wikipedia.dumps:
            logger.info("processing_dump", name=dump.name, file=dump.file)
            async for doc in loader.load(dump.file):
                # In real implementation, write to Sink (JSONL/Parquet)
                logger.debug("ingested_doc", doc_id=doc.doc_id, source="wikipedia")

    async def process_reddit(self):
        if not self.cfg.sources.reddit or not self.cfg.sources.reddit.enabled:
            return

        logger.info("starting_reddit_ingestion")
        loader = RedditLoader()
        for dump in self.cfg.sources.reddit.dumps:
            logger.info("processing_dump", kind=dump.kind, file=dump.file)
            async for doc in loader.load(dump.file):
                logger.debug("ingested_doc", doc_id=doc.doc_id, source="reddit")

    async def process_common_crawl(self):
        if not self.cfg.sources.common_crawl or not self.cfg.sources.common_crawl.enabled:
            return

        logger.info("starting_cc_ingestion")
        loader = CommonCrawlLoader()
        # For each WET path...
        for wet_path in self.cfg.sources.common_crawl.subset.wet_paths:
             logger.info("processing_dump", file=wet_path)
             async for doc in loader.load(wet_path):
                 logger.debug("ingested_doc", doc_id=doc.doc_id, source="common_crawl")

    async def run(self):
        tasks = [
            self.process_wikipedia(),
            self.process_reddit(),
            self.process_common_crawl()
        ]
        await asyncio.gather(*tasks)

@hydra.main(version_base=None, config_path="../../configs", config_name="source")
def main(cfg: DictConfig):
    configure_logging()
    
    # 1. Validate Config
    try:
        # OmegaConf -> Dict -> Pydantic
        # Note: Hydra uses OmegaConf. We convert to container to validate with Pydantic
        cfg_obj = IngestionConfig(**OmegaConf.to_container(cfg, resolve=True))
        logger.info("config_validated", run_id=cfg_obj.run_id)
    except Exception as e:
        logger.error("config_validation_failed", error=str(e))
        return

    # 2. Run
    runner = IngestionRunner(cfg_obj)
    asyncio.run(runner.run())

if __name__ == "__main__":
    main()
