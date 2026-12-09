import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


def score_weights(use_quality: bool) -> dict:
    """Final-score weights. Data confirmed Q stays: S = 0.5P + 0.3T + 0.2Q.
    If USE_QUALITY is false, P and T are rescaled proportionally (0.5/0.8 and 0.3/0.8)."""
    if use_quality:
        return {"preference": 0.5, "trend": 0.3, "quality": 0.2}
    return {"preference": 0.625, "trend": 0.375, "quality": 0.0}


USE_QUALITY = os.getenv("USE_QUALITY", "true").lower() == "true"
_database = os.getenv("DATABASE_PATH", "data/gift_concierge.db")
DATABASE_PATH = _database if Path(_database).is_absolute() else str(ROOT / _database)
WEIGHTS = score_weights(USE_QUALITY)
