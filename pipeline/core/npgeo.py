"""numpy versions of the projection and the hex lookup, for raster sources with millions of points.

They must agree exactly with core/geo.py (Albers, MapProjection) and core/hexgrid.py (HexGrid.cell_at).
"""

from __future__ import annotations

import math

import numpy as np

from .geo import R_EARTH_KM, Albers, EqualEarth
from .hexgrid import SQRT3
from .region import WRAP_WEST_OF


def project(proj, lon, lat):
    """lon/lat arrays (degrees) → map km arrays (x, y) for a MapProjection `proj`."""
    a: Albers = proj._albers
    lon = np.asarray(lon, dtype=np.float64)
    lat = np.asarray(lat, dtype=np.float64)
    lon = np.where(lon < WRAP_WEST_OF, lon + 360.0, lon)
    if isinstance(a, EqualEarth):
        t = np.arcsin(a.M * np.sin(np.radians(lat)))
        t2 = t * t
        t6 = t2 * t2 * t2
        lam = np.radians(lon) - a.lon0
        ax = R_EARTH_KM * 2 * math.sqrt(3) * lam * np.cos(t) / (3 * (9 * a.A4 * t6 * t2 + 7 * a.A3 * t6 + 3 * a.A2 * t2 + a.A1))
        ay = R_EARTH_KM * t * (a.A1 + a.A2 * t2 + t6 * (a.A3 + a.A4 * t2))
        return ax - proj.min_x + proj.margin, proj.max_y - ay + proj.margin
    rho = R_EARTH_KM * np.sqrt(a.c - 2 * a.n * np.sin(np.radians(lat))) / a.n
    theta = a.n * (np.radians(lon) - a.lon0)
    ax, ay = rho * np.sin(theta), a.rho0 - rho * np.cos(theta)
    return ax - proj.min_x + proj.margin, proj.max_y - ay + proj.margin


def cell_at(grid, x, y):
    """Vectorised HexGrid.cell_at: cell index per point, -1 outside the grid."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    R = grid.radius
    q = (SQRT3 / 3 * x - y / 3) / R
    r = (2 / 3 * y) / R
    cx, cz = q, r
    cy = -cx - cz
    rx, ry, rz = np.floor(cx + 0.5), np.floor(cy + 0.5), np.floor(cz + 0.5)
    dx, dy, dz = np.abs(rx - cx), np.abs(ry - cy), np.abs(rz - cz)
    c1 = (dx > dy) & (dx > dz)
    c2 = ~c1 & (dy <= dz)
    rx = np.where(c1, -ry - rz, rx)
    rz = np.where(c2, -rx - ry, rz)
    row = rz.astype(np.int64)
    col = rx.astype(np.int64) + (row - (row & 1)) // 2
    ok = (col >= 0) & (col < grid.cols) & (row >= 0) & (row < grid.rows)
    return np.where(ok, row * grid.cols + col, -1)


def lonlat_grid(west, north, px, shape, lon_step=1):
    """Pixel-centre lon/lat arrays of a north-up grid (rows from `north` down, cols from `west` east)."""
    h, w = shape
    lons = west + (np.arange(w) + 0.5) * px
    lats = north - (np.arange(h) + 0.5) * px
    return np.meshgrid(lons, lats)


def hex_area_km2(radius):
    return 1.5 * SQRT3 * radius * radius


def deg_cell_area_km2(lat, px):
    """Area of a px × px degree cell at latitude `lat` (array), km²."""
    k = math.pi / 180 * R_EARTH_KM
    return (k * px) ** 2 * np.cos(np.radians(lat))
