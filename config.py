import os
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
THUMB_DIR = DATA_DIR / "thumbnails"
DB_PATH = DATA_DIR / "curation.db"

# Ensure directories exist
for d in [DATA_DIR, RAW_DIR, THUMB_DIR]:
    d.mkdir(exist_ok=True)

# Hotkeys (Qt.Key values)
HOTKEY_KEEP = 32          # Space
HOTKEY_DISCARD = 16777223 # Delete
HOTKEY_NEXT = 16777237    # Down arrow
HOTKEY_PREV = 16777235    # Up arrow

# Auto‑tagging labels (for CLIP zero‑shot)
AUTO_TAG_LABELS = ["person", "animal", "landscape", "object", "text"]
AUTO_TAG_THRESHOLD = 0.5

# Parquet export
PARQUET_COMPRESSION = "snappy"