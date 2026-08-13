import yaml
from pathlib import Path
from functools import lru_cache

CONFIG_PATH = Path(__file__).parent.parent / "config.yaml"

@lru_cache()
def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

# Global config instance (since tolerances shouldn't be defined anywhere else)
cfg = load_config()
