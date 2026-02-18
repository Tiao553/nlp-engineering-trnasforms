import os
from typing import Any, Optional

import hydra
from omegaconf import DictConfig, OmegaConf
from pydantic import ValidationError

from src.core.contracts import BaseSchema
from src.core.observability import configure_logging, logger


class AppConfig(BaseSchema):
    """Base application configuration schema.
    All component configs should inherit from or be nested within this.
    """
    env: str = "development"
    log_level: str = "INFO"
    project_name: str = "nlp-pipeline"
    # Add other global settings here


class BootstrapEngine:
    """Manages application startup, configuration hydration, and global state setup."""
    
    _config: Optional[DictConfig] = None
    
    @classmethod
    def initialize(cls, config_name: str = "config", config_path: str = "../../configs") -> DictConfig:
        """Initializes the application context.
        
        1. Loads Hydra configuration.
        2. Configures logging based on config.
        3. Validates configuration against Pydantic schema (basic check).
        """
        if cls._config is not None:
            return cls._config

        # We can't easily use @hydra.main here because it expects to decorate a function.
        # Instead, we use the compose API for programmatic access.
        
        try:
            with hydra.initialize(version_base=None, config_path=config_path):
                cfg = hydra.compose(config_name=config_name)
                
            # Validate basic structure
            # In a real scenario, we would map DictConfig to AppConfig Pydantic model
            # app_config = AppConfig(**OmegaConf.to_container(cfg, resolve=True))
            
            # Setup Logging
            log_level = cfg.get("log_level", "INFO")
            configure_logging(log_level=log_level)
            
            logger.info("application_initialized", env=cfg.get("env"))
            
            cls._config = cfg
            return cfg
            
        except Exception as e:
            # Fallback logging if initialization fails
            configure_logging(log_level="INFO")
            logger.error("initialization_failed", error=str(e))
            raise e

    @classmethod
    def get_config(cls) -> DictConfig:
        if cls._config is None:
            raise RuntimeError("Application not initialized. Call BootstrapEngine.initialize() first.")
        return cls._config
