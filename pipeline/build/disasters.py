"""disasters.json (lazy): earthquakes of magnitude 5+ since 1976 (USGS), by country and province, and the strongest."""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict

from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.paths import WEB_DATA
from ..core.store import load_interim, write_web

REQUIRES = ["_world", "usgs_quakes", "states.json"]
PRODUCES = ["disasters.json"]
RINGS = 3  # offshore quakes count for the province of the nearest land hex within ~3 hexes (≈ 150 km)


def build() -> None:
    w = load_interim("_world")
    q = load_interim("usgs_quakes")
    states = json.loads((WEB_DATA / "states.json").read_text())
    grid, proj, owner = HexGrid(**w["grid"]), MapProjection(**w["projection"]), w["owner"]

    def place(x, y):
        c = grid.cell_at(x, y)
        if c < 0:
            return -1, None
        if owner[c] >= 0:
            return c, owner[c]
        seen, frontier = {c}, [c]
        for _ in range(RINGS):
            ring = [n for f in frontier for n in grid.neighbours(f) if n not in seen]
            seen.update(ring)
            land = [n for n in ring if owner[n] >= 0]
            if land:
                j = min(land, key=lambda n: math.dist(grid.center(*grid.col_row(n)), (x, y)))
                return c, owner[j]
            frontier = ring
        return c, None

    by_country = defaultdict(lambda: {"count": 0, "m6": 0, "m7": 0, "max": None})
    by_state = defaultdict(lambda: {"count": 0, "m6": 0, "m7": 0, "max": None})
    by_year = defaultdict(Counter)
    rows = []
    for e in q["quakes"]:
        x, y = proj(e["lon"], e["lat"])
        cell, o = place(x, y)
        iso = states[o]["country"] if o is not None else None
        rec = {"date": e["t"], "mag": e["mag"], "depth": e["depth"], "x": round(x, 1), "y": round(y, 1), "cell": cell,
               "place": e.get("place"), "country": iso, "state": states[o]["abbr"] if o is not None else None, "id": e["id"]}
        rows.append(rec)
        by_year[int(e["t"][:4])][iso or "sea"] += 1
        for d in ([by_country[iso]] if iso else []) + ([by_state[states[o]["abbr"]]] if o is not None else []):
            d["count"] += 1
            d["m6"] += e["mag"] >= 6
            d["m7"] += e["mag"] >= 7
            if d["max"] is None or e["mag"] > d["max"]["mag"]:
                d["max"] = {k: rec[k] for k in ("date", "mag", "place", "depth")}
    rows.sort(key=lambda r: (-r["mag"], r["date"]))
    yrs = sorted(by_year)
    print(f"    {len(rows)} quakes; {sum(1 for r in rows if r['country'])} within ~150 km of the six countries' land")
    write_web("disasters.json", {
        "version": 1, "sources": ["usgs_quakes"], "vintage": {"quakes": q.get("vintage") if isinstance(q, dict) else None},
        "quakes": {"min_mag": q["min_mag"], "years": q["years"], "as_of": q["as_of"],
                   "rule": f"규모 {q['min_mag']:g} 이상 지진(USGS ComCat, {q['years'][0]}년-{q['as_of']}). 진앙이 바다에 있으면 약 150 km 안의 가장 가까운 육지 육각형이 속한 성·도로 센다.",
                   "top": rows[:60], "by_country": dict(by_country), "states": dict(by_state),
                   "by_year": [{"year": y, **dict(by_year[y]), "total": sum(by_year[y].values())} for y in yrs]},
    })
