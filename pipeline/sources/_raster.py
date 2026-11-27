"""Helpers for raster sources (numpy + rasterio): read a lon/lat window of a GeoTIFF, block-aggregate, and cache
derived arrays in data/raw/<source>/ with a manifest entry like any download (so the Almanac can cite them)."""

from __future__ import annotations

import hashlib
import math

import numpy as np

from ..core import fetch
from ..core.region import LAT, LON, lon_pieces


def cache_arrays(source_id: str, rel_path: str, url: str, make, note: str, force: bool = False):
    """Run make() → {name: array} once and save it as an .npz under data/raw/<source_id>/<rel_path>."""
    def attempt(tmp):
        arrays = make()
        with open(tmp, "wb") as f:
            np.savez_compressed(f, **arrays)
        data = tmp.read_bytes()
        return hashlib.sha256(data).hexdigest(), len(data)
    return fetch._download_with(source_id, url, rel_path, attempt, force=force, note=f" ({note})", extra={"derived": note})


def read_window(ds, band: int, lon0: float, lon1: float, lat0: float, lat1: float, factor: int = 1, how: str = "sum"):
    """Read [lon0, lon1] × [lat0, lat1] (degrees, lon in -180..180) of band `band` from an open rasterio dataset in a
    north-up lon/lat grid, aggregated by `factor` × `factor` pixel blocks (sum or mean, NaN/nodata → 0 for sum).
    Returns (array, west, north, pixel_deg)."""
    from rasterio.windows import Window

    t = ds.transform
    px = t.a
    c0 = max(0, math.floor((lon0 - t.c) / px))
    c1 = min(ds.width, math.ceil((lon1 - t.c) / px))
    r0 = max(0, math.floor((t.f - lat1) / -t.e))
    r1 = min(ds.height, math.ceil((t.f - lat0) / -t.e))
    c1 -= (c1 - c0) % factor
    r1 -= (r1 - r0) % factor
    nodata = ds.nodatavals[band - 1]
    out = np.zeros(((r1 - r0) // factor, (c1 - c0) // factor), dtype=np.float64)
    strip = 240 * factor
    for rs in range(r0, r1, strip):
        re = min(r1, rs + strip)
        a = ds.read(band, window=Window(c0, rs, c1 - c0, re - rs)).astype(np.float64)
        if nodata is not None:
            a[a == nodata] = np.nan
        a[a < -1e30] = np.nan
        h = (re - rs) // factor
        blocks = a[: h * factor].reshape(h, factor, -1, factor)
        if how == "sum":
            v = np.nansum(blocks, axis=(1, 3))
        else:
            v = np.nanmean(blocks, axis=(1, 3))
        out[(rs - r0) // factor:(rs - r0) // factor + h] = v
    return out, t.c + c0 * px, t.f + r0 * t.e, px * factor


def read_region(ds, band: int, factor: int = 1, how: str = "sum"):
    """The region window (core/region.py LON/LAT, wrapped east of 180°) as one array whose columns run from
    LON[0] eastward past 180° to LON[1]. Returns (array, west, north, pixel_deg)."""
    pieces = lon_pieces()
    a, west, north, px = read_window(ds, band, pieces[0][0], pieces[0][1], LAT[0], LAT[1], factor, how)
    if len(pieces) == 1:
        return a, west, north, px
    b, _, north_b, _ = read_window(ds, band, pieces[1][0], pieces[1][1], LAT[0], LAT[1], factor, how)
    n = min(a.shape[0], b.shape[0])
    return np.concatenate([a[:n], b[:n]], axis=1), west, north, px
