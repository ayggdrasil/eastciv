"""The map's region: the six countries, their display names and colours, and the lon/lat window.

Everything that is "which part of the world" lives here, so the sources and builders stay generic.
"""

from __future__ import annotations

# Order = the order countries are listed in the UI. iso3 codes as in Natural Earth (ADM0_A3) and the World Bank.
COUNTRIES = [
    {"iso3": "KOR", "name": "대한민국", "short": "한국", "en": "South Korea", "capital": "서울", "color": "#3d6fc4", "emblem": "☯"},
    {"iso3": "PRK", "name": "조선민주주의인민공화국", "short": "북한", "en": "North Korea", "capital": "평양", "color": "#8a52b0", "emblem": "★"},
    {"iso3": "CHN", "name": "중화인민공화국", "short": "중국", "en": "China", "capital": "베이징", "color": "#d0453a", "emblem": "✦"},
    {"iso3": "JPN", "name": "일본", "short": "일본", "en": "Japan", "capital": "도쿄", "color": "#ece3d2", "emblem": "●"},
    {"iso3": "RUS", "name": "러시아 연방", "short": "러시아", "en": "Russia", "capital": "모스크바", "color": "#d9ad3c", "emblem": "✚"},
    {"iso3": "MNG", "name": "몽골", "short": "몽골", "en": "Mongolia", "capital": "울란바토르", "color": "#2fa39a", "emblem": "◆"},
]
ISO3 = [c["iso3"] for c in COUNTRIES]
BY_ISO3 = {c["iso3"]: c for c in COUNTRIES}

# Natural Earth files Hong Kong and Macau as their own map units; both are Special Administrative Regions of China,
# so their admin-1 units are listed under China (as the UN statistics do).
ADM0_ALIASES = {"HKG": "CHN", "MAC": "CHN"}

# Projection: Albers equal-area conic centred on 105°E (central China, the middle of Russia's span from
# Kaliningrad at 20°E to Chukotka at 170°W), standard parallels 25°N and 65°N.
ALBERS = {"lat1": 25.0, "lat2": 65.0, "lat0": 45.0, "lon0": 105.0}

# Longitudes west of this are wrapped east (+360) so Chukotka (east of 180°) stays next to the rest of Russia.
WRAP_WEST_OF = -100.0

# lon/lat window that sources clip to (wrapped longitudes, so 190 = 170°W). Generous: the map rectangle
# (the six countries plus a margin) is fitted inside it by the world builder.
LON = (15.0, 195.0)
LAT = (10.0, 83.0)


def wrap_lon(lon: float) -> float:
    return lon + 360.0 if lon < WRAP_WEST_OF else lon


def in_window(lon: float, lat: float, pad: float = 0.0) -> bool:
    lon = wrap_lon(lon)
    return LON[0] - pad <= lon <= LON[1] + pad and LAT[0] - pad <= lat <= LAT[1] + pad
