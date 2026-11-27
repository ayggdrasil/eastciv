"""ESA CCI / C3S global land cover 2020 (300 m), read from the Cloud-Optimized GeoTIFFs on Microsoft's Planetary
Computer at 1/8 resolution (~2.4 km pixels), which is plenty for 30 km hexes."""

import json
import urllib.request

import numpy as np

from ..core.region import LAT, LEGACY_RAW, lon_pieces
from ..core.source import Source, SourceInfo
from ._raster import cache_arrays

YEAR = 2020
VERSION = "v2.1.1"


def _tile_name(lat0: int, lon0: int) -> str:
    return f"{'N' if lat0 >= 0 else 'S'}{abs(lat0):02d}{'E' if lon0 >= 0 else 'W'}{abs(lon0):03d}"


def _tiles() -> list[str]:
    """The 45° tiles (named by their south-west corner) that cover the region window."""
    out = []
    for lat0 in range(-90, 90, 45):
        if lat0 + 45 <= LAT[0] or lat0 >= LAT[1]:
            continue
        for lo, hi in lon_pieces():
            for lon0 in range(-180, 180, 45):
                if lon0 + 45 > lo and lon0 < hi:
                    t = _tile_name(lat0, lon0)
                    if t not in out:
                        out.append(t)
    return out


# The first map listed its tiles by hand (no land of its six countries lies in N00W180).
TILES = ["N00E000", "N00E045", "N00E090", "N00E135", "N45E000", "N45E045", "N45E090", "N45E135", "N45W180"] if LEGACY_RAW else _tiles()
FACTOR = 8
BLOB = "https://landcoverdata.blob.core.windows.net/esa-cci-lc/cog/{v}/{t}/{y}/C3S-LC-L4-LCCS-Map-300m-P1Y-{y}-{v}-{t}-lccs_class.tif"
TOKEN_URL = "https://planetarycomputer.microsoft.com/api/sas/v1/token/esa-cci-lc"


def _file(t: str) -> str:
    return f"{YEAR}/{t}_x{FACTOR}.npz" if LEGACY_RAW else f"{YEAR}/{t}_x{FACTOR}_full.npz"


class EsaCciLandCover(Source):
    info = SourceInfo(
        id="esa_cci_lc",
        title=f"ESA CCI / C3S global land cover {YEAR} (300 m)",
        publisher="ESA Climate Change Initiative and Copernicus Climate Change Service (via Microsoft Planetary Computer)",
        homepage="https://planetarycomputer.microsoft.com/dataset/esa-cci-lc",
        license="ESA CCI Land Cover licence (free use with attribution) / Copernicus licence",
        description=f"Land cover classes (LCCS) for {YEAR}, read at ~2.4 km pixels (every 8th 300 m pixel, nearest) from the "
        "Cloud-Optimized GeoTIFFs. Each hex's cover is the largest group among its pixels (forest, cropland, grassland, "
        "shrub, sparse/bare, wetland, urban, ice); irrigated cropland (class 20) stands in for paddy fields.",
        used_for=["Land cover of every hex", "Land lenses (forest, cropland, urban shares)", "Rice (irrigated cropland) resources"],
    )

    def fetch(self, force=False):
        token = None
        for t in TILES:
            url = BLOB.format(v=VERSION, t=t, y=YEAR)

            def make(url=url):
                nonlocal token
                import rasterio
                from rasterio.enums import Resampling
                if token is None:
                    with urllib.request.urlopen(TOKEN_URL, timeout=60) as r:
                        token = json.load(r)["token"]
                with rasterio.open(f"{url}?{token}") as ds:
                    h, w = ds.height // FACTOR, ds.width // FACTOR
                    a = ds.read(1, out_shape=(h, w), resampling=Resampling.nearest)
                    tr = ds.transform
                    px = tr.a * FACTOR
                    north = tr.f
                    # the first map kept only its own latitudes; later maps cache whole tiles (shared by regions)
                    r0 = max(0, int((north - LAT[1]) / px)) if LEGACY_RAW else 0
                    r1 = min(h, int((north - LAT[0]) / px) + 1) if LEGACY_RAW else h
                    return {"lccs": a[r0:r1].astype(np.uint8), "west": np.float64(tr.c), "north": np.float64(north - r0 * px),
                            "px": np.float64(px)}
            cache_arrays(self.id, _file(t), url, make, f"lccs_class at 1/{FACTOR} resolution, nearest", force=force)

    def process(self):
        files = [_file(t) for t in TILES]
        return {"vintage": f"ESA CCI / C3S land cover {YEAR} ({VERSION}), ~2.4 km sampling", "_files": files,
                "tiles": [str(self.raw_dir / f) for f in files]}
