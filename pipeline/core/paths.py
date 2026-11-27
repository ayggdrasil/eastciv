"""Well-known project directories. Interim and web data are per region (core/region.py)."""

from pathlib import Path

from .region import REGION

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = DATA / "raw"  # untouched downloads, one folder per source (git-ignored), shared by all regions
INTERIM = DATA / "interim" / REGION  # per-source cleaned JSON for this region (git-ignored)
WEB = ROOT / "web"
WEB_DATA = WEB / "data" / REGION  # what the browser loads for this region
