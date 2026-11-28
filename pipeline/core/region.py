"""The map's region: which countries, their display names and colours, the projection and the lon/lat window.

Everything that is "which part of the world" lives in a profile module in core/regions/ (neasia, seasia, southasia,
europe). This module loads the one named by the EASTCIV_REGION environment variable (default neasia; the CLI's
--region flag sets it) and re-exports its settings, so the sources and builders stay generic.
"""

from __future__ import annotations

import importlib
import os

from .regions import ALL as ALL_REGIONS

REGION = os.environ.get("EASTCIV_REGION", "neasia")
if REGION not in ALL_REGIONS:
    raise SystemExit(f"unknown region {REGION!r} (one of: {', '.join(ALL_REGIONS)})")
_p = importlib.import_module(f".regions.{REGION}", __package__)

ID: str = _p.ID
NAME: str = _p.NAME
EN: str = _p.EN
SHORT: str = _p.SHORT
GROUP: str = _p.GROUP
GROUP_EN: str = _p.GROUP_EN
COUNTRIES: list[dict] = _p.COUNTRIES
ISO3 = [c["iso3"] for c in COUNTRIES]
BY_ISO3 = {c["iso3"]: c for c in COUNTRIES}

ADM0_ALIASES: dict = getattr(_p, "ADM0_ALIASES", {})
EXTRA_ECONOMIES: list = getattr(_p, "EXTRA_ECONOMIES", [])
WB_CODES: dict = getattr(_p, "WB_CODES", {})
IMF_CODES: dict = getattr(_p, "IMF_CODES", {})
# Codes other datasets use for our map units (UN WUP, DOSE, WRI): XKX → KOS, SSD → SDS, ESH → SAH ...
CODE_ALIASES: dict = {**{v: k for k, v in WB_CODES.items() if v}, **getattr(_p, "CODE_ALIASES", {})}
WIKIDATA_QIDS: dict = getattr(_p, "WIKIDATA_QIDS", {})
PROVINCE_COUNTRY: dict = getattr(_p, "PROVINCE_COUNTRY", {})
EXCLUDE: set = getattr(_p, "EXCLUDE", set())
FOREIGN_PROVINCES: set = getattr(_p, "FOREIGN_PROVINCES", set())  # excluded provinces whose land is drawn foreign
MERGE_A3: dict = getattr(_p, "MERGE_A3", {})
GROUPING: dict = getattr(_p, "GROUPING", {})
GROUP_KEY: dict = getattr(_p, "GROUP_KEY", {})
GROUP_KO: dict = getattr(_p, "GROUP_KO", {})
KO_SUFFIX: dict = getattr(_p, "KO_SUFFIX", {})

ALBERS: dict = getattr(_p, "ALBERS", None)
EQUAL_EARTH: dict = getattr(_p, "EQUAL_EARTH", None)  # the world map: Equal Earth instead of Albers
PROJECTION_KO: str = _p.PROJECTION_KO
WRAP_WEST_OF: float = _p.WRAP_WEST_OF
LON: tuple = _p.LON  # the data window: rasters, quakes and outlines are read for this whole box
LAT: tuple = _p.LAT
# Provinces whose label point lies outside this (narrower) box are overseas and left out; default: the data window.
PROVINCE_LON: tuple = getattr(_p, "PROVINCE_LON", LON)
PROVINCE_LAT: tuple = getattr(_p, "PROVINCE_LAT", LAT)
HEX_KM: float = _p.HEX_KM
MARGIN_KM: float = _p.MARGIN_KM

RICE_COUNTRIES: set = getattr(_p, "RICE_COUNTRIES", set())
RICE_NOTE: str = getattr(_p, "RICE_NOTE", "")
COMTRADE_REPORTERS: list = getattr(_p, "COMTRADE_REPORTERS", ISO3)
TRADE_ZONES: list = getattr(_p, "TRADE_ZONES", ISO3)
TRADE_ZONE_NAME: dict = getattr(_p, "TRADE_ZONE_NAME", {})
TRADE_NOTE: str = getattr(_p, "TRADE_NOTE", "")
TRADE_MIN_USD: float = getattr(_p, "TRADE_MIN_USD", 3e8)
TRADE_CHAPTER_PAIRS = getattr(_p, "TRADE_CHAPTER_PAIRS", None)
TRADE_SOURCE: str = getattr(_p, "TRADE_SOURCE", "comtrade")  # or "imf" (IMF IMTS totals, no HS chapters)
QUAKE_PERIODS = getattr(_p, "QUAKE_PERIODS", None)  # finer year ranges when a window holds 20,000+ quakes a period
ETOPO_STRIDE: int = getattr(_p, "ETOPO_STRIDE", 5)  # ETOPO1 sampling (arc-minutes in latitude)

ENERGY_MIN: dict = getattr(_p, "ENERGY_MIN", {})
CITY_NOTE: str = getattr(_p, "CITY_NOTE", "")
CITY_MIN_POP: int = getattr(_p, "CITY_MIN_POP", 200_000)  # cities this big are always on the map
WIKIDATA_NOTE: str = getattr(_p, "WIKIDATA_NOTE", "나라마다 다르다")
WIKIDATA_CHUNK: dict = getattr(_p, "WIKIDATA_CHUNK", {})
WIKIDATA_AS_OF: str = getattr(_p, "WIKIDATA_AS_OF", "2026-11-27")
PEDIA: list = getattr(_p, "PEDIA", [])
FOREIGN_NOTE: str = getattr(_p, "FOREIGN_NOTE", "")
LEGACY_RAW: bool = getattr(_p, "LEGACY_RAW", False)


def raw_rel(rel: str) -> str:
    """Where a region-specific raw file lives inside data/raw/<source>/ (the first map's files sit at the top)."""
    return rel if LEGACY_RAW else f"{REGION}/{rel}"


def wrap_lon(lon: float) -> float:
    return lon + 360.0 if lon < WRAP_WEST_OF else lon


def in_window(lon: float, lat: float, pad: float = 0.0) -> bool:
    lon = wrap_lon(lon)
    return LON[0] - pad <= lon <= LON[1] + pad and LAT[0] - pad <= lat <= LAT[1] + pad


def in_province_window(lon: float, lat: float) -> bool:
    lon = wrap_lon(lon)
    return PROVINCE_LON[0] <= lon <= PROVINCE_LON[1] and PROVINCE_LAT[0] <= lat <= PROVINCE_LAT[1]


def lon_pieces(east_edge: float = 180.0) -> list[tuple[float, float]]:
    """The window's longitudes as plain -180..180 ranges: two pieces when it runs east past 180° (Chukotka)."""
    if LON[1] > 180.0:
        return [(LON[0], east_edge), (-180.0, LON[1] - 360.0)]
    return [(LON[0], LON[1])]
