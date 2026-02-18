import pytest
from src.core.engine import BootstrapEngine
from omegaconf import DictConfig

# Note: We reset the singleton state for testing purposes, though it's tricky with class attributes.
# For unit tests, we can mock hydra or just test the logic.

def test_bootstrap_initialization():
    # Attempt to initialize with the default config we created in `configs/config.yaml`
    # We need to point to the correct relative path for configs
    import os
    
    # Assuming tests are run from root
    config_path = "../../configs" 
    
    # If the config file exists, this should succeed
    if os.path.exists("configs/config.yaml"):
        cfg = BootstrapEngine.initialize(config_name="config", config_path="../../configs")
        assert isinstance(cfg, DictConfig)
        assert cfg.log_level == "DEBUG"
        assert cfg.env == "test"
        
        # Singleton check
        cfg2 = BootstrapEngine.get_config()
        assert cfg2 is cfg
