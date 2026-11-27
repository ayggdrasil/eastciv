"""Tile improvements: expressways, major highways and railroads rasterised onto hex links, plus ports and airports.

Lines are never shipped as polylines. Each Natural Earth 1:10m line is sampled every SAMPLE_KM along its length,
each sample is mapped to its hex, a cell the line only clips at a corner is dropped, and every step between two
cells becomes a link between neighbouring cells (a step that skips cells is filled with a hex line walk). The
browser draws a link as a road or rail segment from hex centre to hex centre. (Method from usaciv.)
"""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict

from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.paths import WEB_DATA
from ..core.region import ID
from ..core.store import load_interim, load_interim_payload, write_web

REQUIRES = ["_world", "natural_earth_roads", "cities.json", "states.json"]
PRODUCES = ["infrastructure.json"]

SAMPLE_KM = 4.0
MAJOR_MAX_SCALERANK = 6
ROAD_MAX_SCALERANK = 4
RAIL_MAX_SCALERANK = 7
RAIL_MAIN_SCALERANK = 5
SITE_RINGS = 2
ROAD_CLASSES = [{"id": "interstate", "name": "고속도로"}, {"id": "major", "name": "간선도로"}]
RAIL_TIERS = [{"id": "main", "name": "간선 철도"}, {"id": "secondary", "name": "지선 철도"}]
HUBS = {"L": "주요 국제공항", "M": "중형 공항", "S": "소형·군용 공항", "N": "기타"}
RULES = {
    "roads": "Natural Earth 1:10m 도로를 4 km마다 표본 추출해 육각형 중심끼리의 연결로 바꿨다. 0등급: Natural Earth가 고속도로"
             "(expressway)로 표시한 모든 도로. 1등급: 축척 등급 6 이하의 주요 간선도로와 4 이하의 일반 도로(시베리아 연방도로 등) 가운데 "
             "고속도로가 이미 지나지 않는 연결. 선형은 일반화된 지도 그림이며 교통량 자료가 없다.".replace("시베리아 연방도로", "시베리아 연방도로" if ID == "neasia" else "장거리 국도"),
    "rail": f"Natural Earth 1:10m 철도 가운데 축척 등급 {RAIL_MAX_SCALERANK} 이하. 등급 {RAIL_MAIN_SCALERANK} 이하는 간선. "
            + ("중국의 고속철도망 대부분과 최근 개통 노선은 Natural Earth에 없다." if ID == "neasia" else "고속철도 대부분과 최근 개통 노선은 Natural Earth에 없다."),
    "ports": "Natural Earth 1:10m 항구. 물동량 자료가 없어 Natural Earth의 축척 등급(작을수록 중요) 순으로 정렬했다.",
    "airports": "Natural Earth 1:10m 공항 가운데 주요(major)·중형(mid) 공항과 군 겸용 공항. 승객 수 자료는 없다.",
}


# ------------------------------------------------------------------ hex helpers


def _axial(grid: HexGrid, cell: int) -> tuple[int, int]:
    col, row = grid.col_row(cell)
    return col - (row - (row & 1)) // 2, row


def _from_axial(grid: HexGrid, q: int, r: int) -> int:
    col = q + (r - (r & 1)) // 2
    if 0 <= col < grid.cols and 0 <= r < grid.rows:
        return grid.index(col, r)
    return -1


def hex_distance(grid: HexGrid, a: int, b: int) -> int:
    (q1, r1), (q2, r2) = _axial(grid, a), _axial(grid, b)
    return (abs(q1 - q2) + abs(r1 - r2) + abs((q1 + r1) - (q2 + r2))) // 2


def hex_walk(grid: HexGrid, a: int, b: int) -> list[int]:
    """Cells on the hex line from a to b, both included (cube lerp with a tiny nudge to break ties)."""
    n = hex_distance(grid, a, b)
    if n <= 1:
        return [a, b] if a != b else [a]
    (q1, r1), (q2, r2) = _axial(grid, a), _axial(grid, b)
    out = []
    for i in range(n + 1):
        t = i / n
        x = q1 + (q2 - q1) * t + 1e-6
        z = r1 + (r2 - r1) * t + 1e-6
        y = -x - z
        rx, ry, rz = round(x), round(y), round(z)
        dx, dy, dz = abs(rx - x), abs(ry - y), abs(rz - z)
        if dx > dy and dx > dz:
            rx = -ry - rz
        elif dy <= dz:
            rz = -rx - ry
        c = _from_axial(grid, rx, rz)
        if c >= 0 and (not out or out[-1] != c):
            out.append(c)
    return out


def sample_cells(grid: HexGrid, pts: list[tuple[float, float]], keep=None) -> list[list[int]]:
    """Runs of distinct consecutive cells along a projected line, sampled every SAMPLE_KM. `keep(x, y)` False
    breaks the run (the sample is dropped)."""
    runs, run = [], []

    def add(x, y):
        nonlocal run
        if keep is not None and not keep(x, y):
            if len(run) > 1:
                runs.append(run)
            run = []
            return
        c = grid.cell_at(x, y)
        if c < 0:
            return
        if not run or run[-1] != c:
            run.append(c)

    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        steps = max(1, math.ceil(math.hypot(x1 - x0, y1 - y0) / SAMPLE_KM))
        for i in range(steps):
            t = i / steps
            add(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
    if pts:
        add(*pts[-1])
    if len(run) > 1:
        runs.append(run)
    return runs


def straighten(grid: HexGrid, run: list[int]) -> list[int]:
    """Drop detour cells: where the cells before and after a cell are neighbours themselves, the line only clipped
    that cell's corner. Without this, a road running along a row boundary zigzags between two rows."""
    out = []
    for c in run:
        while len(out) >= 2 and c in grid.neighbours(out[-2]):
            out.pop()
        if not out or out[-1] != c:
            out.append(c)
    return out


def links_of(grid: HexGrid, run: list[int]) -> list[tuple[int, int]]:
    out = []
    run = straighten(grid, [c for path in ([run[0]], *(hex_walk(grid, a, b)[1:] for a, b in zip(run, run[1:])))
                            for c in path])
    for a, b in zip(run, run[1:]):
        path = hex_walk(grid, a, b)
        for u, v in zip(path, path[1:]):
            if u != v:
                out.append((u, v) if u < v else (v, u))
    return out


# ------------------------------------------------------------------ roads and rail


def build_roads(grid, proj, owner, ne):
    cls_of = defaultdict(lambda: 9)
    names = defaultdict(Counter)
    for f in ne["roads"]:
        sr = f["scalerank"] if f["scalerank"] is not None else 99
        expressway = f["expressway"] == 1
        major = (f["type"] == "Major Highway" and sr <= MAJOR_MAX_SCALERANK) or \
                (f["type"] in ("Road", "Secondary Highway", "Major Highway") and sr <= ROAD_MAX_SCALERANK)
        if not (expressway or major):
            continue
        cls = 0 if expressway else 1
        name = f["name"]
        for line in f["lines"]:
            pts = [proj(lon, lat) for lon, lat in line]
            for run in sample_cells(grid, pts):
                for a, b in links_of(grid, run):
                    if owner[a] < 0 or owner[b] < 0:
                        continue  # only on our land: no roads drawn into the fog or over the sea
                    if cls < cls_of[(a, b)]:
                        cls_of[(a, b)] = cls
                        names[(a, b)].clear()
                    if cls == cls_of[(a, b)] and name:
                        names[(a, b)][name] += 1
    roads = []
    for (a, b), cls in sorted(cls_of.items()):
        nm = names[(a, b)].most_common(1)[0][0] if names[(a, b)] else None
        roads.append([a, b, cls, nm])
    return roads


def build_rail(grid, proj, owner, ne):
    tier_of = {}
    for f in ne["rail"]:
        sr = f["scalerank"] if f["scalerank"] is not None else 99
        if sr > RAIL_MAX_SCALERANK:
            continue
        tier = 0 if sr <= RAIL_MAIN_SCALERANK else 1
        for line in f["lines"]:
            pts = [proj(lon, lat) for lon, lat in line]
            for run in sample_cells(grid, pts):
                for a, b in links_of(grid, run):
                    if owner[a] < 0 or owner[b] < 0:
                        continue
                    tier_of[(a, b)] = min(tier, tier_of.get((a, b), 9))
    return [[a, b, t] for (a, b), t in sorted(tier_of.items())]


# ------------------------------------------------------------------ sites


class Locator:
    def __init__(self, world, grid, proj):
        self.grid, self.proj = grid, proj
        self.owner = world["owner"]
        self.states = json.loads((WEB_DATA / "states.json").read_text())
        cities = json.loads((WEB_DATA / "cities.json").read_text())
        self.city_of = {}
        for c in cities:
            self.city_of.setdefault(c["cell"], c["id"])
        for c in cities:
            for j in c["footprint"]:
                self.city_of.setdefault(j, c["id"])

    def land_cell(self, x, y, rings=SITE_RINGS) -> int:
        grid, owner = self.grid, self.owner
        cell = grid.cell_at(x, y)
        if cell < 0:
            return -1
        if owner[cell] >= 0:
            return cell
        seen, frontier = {cell}, [cell]
        for _ in range(rings):
            ring = [n for c in frontier for n in grid.neighbours(c) if n not in seen]
            ring = list(dict.fromkeys(ring))
            seen.update(ring)
            land = [n for n in ring if owner[n] >= 0]
            if land:
                return min(land, key=lambda n: math.dist(grid.center(*grid.col_row(n)), (x, y)))
            frontier = ring
        return -1

    def place(self, lon, lat):
        x, y = self.proj(lon, lat)
        cell = self.land_cell(x, y)
        if cell < 0:
            return None
        st = self.states[self.owner[cell]]
        return {"x": round(x, 1), "y": round(y, 1), "cell": cell, "county": st["fips"], "cbsa": self.city_of.get(cell),
                "state": st["abbr"], "country": st["country"]}


def build() -> None:
    world = load_interim("_world")
    grid, proj, owner = HexGrid(**world["grid"]), MapProjection(**world["projection"]), world["owner"]
    ne = load_interim("natural_earth_roads")
    roads = build_roads(grid, proj, owner, ne)
    rail = build_rail(grid, proj, owner, ne)
    loc = Locator(world, grid, proj)
    ports, airports = [], []
    for k, p in enumerate(sorted(ne["ports"], key=lambda p: (p["scalerank"] or 99, p["name"] or ""))):
        at = loc.place(p["lon"], p["lat"])
        if at:
            ports.append({"id": f"port-{k}", "name": p["name"], "type": "coastal", "rank": len(ports) + 1, "scalerank": p["scalerank"],
                          "tons": None, "year": None, **at})
    for a in sorted(ne["airports"], key=lambda a: (a["scalerank"] or 99, a["name"] or "")):
        t = (a["type"] or "")
        if not any(k in t for k in ("major", "mid")):
            continue
        at = loc.place(a["lon"], a["lat"])
        if at:
            hub = "L" if "major" in t else "M" if "military" not in t else "S"
            airports.append({"id": a["iata"] or f"ap-{len(airports)}", "name": a["name"], "city": None, "hub": hub, "iata": a["iata"],
                             "scalerank": a["scalerank"], "military": "military" in t, "enplanements": None, "enplanements_prev": None,
                             "cargo_lbs": None, "year": None, "wikidata": a.get("wikidata"), **at})
    ids = Counter(a["id"] for a in airports)
    for k, a in enumerate(airports):
        if ids[a["id"]] > 1:
            a["id"] = f"{a['id']}-{k}"
    vin = load_interim_payload("natural_earth_roads")["vintage"]
    write_web("infrastructure.json", {
        "version": 1, "vintage": {"roads": vin, "rail": vin, "ports": vin, "airports": vin}, "sources": ["natural_earth_roads"],
        "rules": RULES, "road_classes": ROAD_CLASSES, "rail_tiers": RAIL_TIERS, "hubs": HUBS,
        "roads": roads, "rail": rail, "ports": ports, "airports": airports,
    })
    n0 = sum(1 for r in roads if r[2] == 0)
    print(f"    roads: {n0} expressway + {len(roads) - n0} major links; rail: {len(rail)} links; {len(ports)} ports, {len(airports)} airports")
