"""Settings from config.yaml."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

ROOT = Path(__file__).parent.parent


class Section(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Images(Section):
    max_long_edge: int
    sharpness_min: float
    brightness_min: float
    brightness_max: float
    reject_poor_quality: bool


class Duplicates(Section):
    max_distance: int
    days: int


class Reading(Section):
    model: str
    confidence_min: int


class Config(Section):
    images: Images
    duplicates: Duplicates
    reading: Reading


def load_config(path: Path = ROOT / "config.yaml") -> Config:
    return Config.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
