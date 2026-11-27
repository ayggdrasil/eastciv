"""Natural Earth vector layers: countries, provinces, lakes, rivers, places, roads, rail, ports and airports."""

from __future__ import annotations

from ..core.geo import geojson_lines, geojson_rings, load_geojson
from ..core.region import ADM0_ALIASES, ISO3, PROVINCE_COUNTRY, in_window, wrap_lon
from ..core.source import Source, SourceInfo

# Pinned to a release tag so the content (and sha256) cannot change under the same URL.
TAG = "v5.1.2"
BASE = f"https://raw.githubusercontent.com/nvkelso/natural-earth-vector/{TAG}/geojson"
SIMPLIFY_DEG = 0.008  # Douglas–Peucker tolerance for outlines (~0.9 km): far below a 30 km hex


def _dp(pts, tol):
    """Douglas–Peucker simplification of a lon/lat polyline (iterative)."""
    if len(pts) < 4:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x0, y0), (x1, y1) = pts[a], pts[b]
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy
        best, bi = -1.0, -1
        for i in range(a + 1, b):
            px, py = pts[i]
            if L2 == 0:
                d = (px - x0) ** 2 + (py - y0) ** 2
            else:
                t = max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / L2))
                d = (px - x0 - t * dx) ** 2 + (py - y0 - t * dy) ** 2
            if d > best:
                best, bi = d, i
        if bi > 0 and best > tol * tol:
            keep[bi] = True
            stack.append((a, bi))
            stack.append((bi, b))
    return [p for p, k in zip(pts, keep) if k]


def _wrap_ring(ring):
    """Wrap a ring's longitudes east of 180° consistently (Chukotka) so it does not jump across the map."""
    return [(wrap_lon(x), y) for x, y in ring]


def _rings(geom, simplify=True):
    out = []
    for r in geojson_rings(geom):
        r = _wrap_ring(r)
        if simplify:
            r = _dp(r, SIMPLIFY_DEG)
        if len(r) >= 4:
            out.append([(round(x, 4), round(y, 4)) for x, y in r])
    return out


def _polys(geom):
    """Polygons as lists of rings (exterior first, then holes), wrapped and simplified; empty polygons dropped."""
    t, c = geom["type"], geom["coordinates"]
    polys = [c] if t == "Polygon" else c if t == "MultiPolygon" else []
    out = []
    for poly in polys:
        rings = []
        for k, ring in enumerate(poly):
            r = _dp(_wrap_ring([(x, y) for x, y, *_ in ring]), SIMPLIFY_DEG)
            if len(r) >= 4:
                rings.append([(round(x, 4), round(y, 4)) for x, y in r])
            elif k == 0:
                break
        if rings:
            out.append(rings)
    return out


def _ring_in_window(ring):
    return any(in_window(x, y, pad=2.0) for x, y in ring[:: max(1, len(ring) // 50)] + [ring[0]])


def _s(v):
    return str(v).strip() if v not in (None, "", -99, "-99") else None


class NaturalEarth(Source):
    info = SourceInfo(
        id="natural_earth",
        title="Natural Earth 1:10m (countries, provinces, lakes, rivers, places)",
        publisher="Natural Earth",
        homepage="https://www.naturalearthdata.com/",
        license="Public domain",
        description="Country and first-level division outlines (provinces, prefectures, oblasts, aimags…), lakes, rivers and "
        "populated places. Borders follow Natural Earth's default (de facto) boundaries; this is a data visualizer, not a "
        f"statement on any disputed territory. Files are pinned to the natural-earth-vector release {TAG}.",
        used_for=["Land and water", "Province borders and names (Korean names from name_ko)", "Foreign land (fogged)",
                  "Lakes", "Rivers", "Korean city names"],
    )

    FILES = ["ne_10m_admin_0_countries", "ne_10m_admin_1_states_provinces", "ne_10m_lakes",
             "ne_10m_rivers_lake_centerlines", "ne_10m_populated_places"]

    def _path(self, name):
        return f"{TAG}/{name}.geojson"

    def fetch(self, force=False):
        for name in self.FILES:
            self.download(f"{BASE}/{name}.geojson", self._path(name), force=force)

    def _features(self, name):
        return load_geojson(self.raw_dir / self._path(name))

    def process(self):
        countries = []  # every country with land in the window (ours and foreign)
        for f in self._features("ne_10m_admin_0_countries"):
            p = f["properties"]
            a3 = p.get("ADM0_A3")
            polys = [pl for pl in _polys(f["geometry"]) if _ring_in_window(pl[0])]
            if polys:
                countries.append({"iso3": ADM0_ALIASES.get(a3, a3), "a3": a3, "name": p.get("ADMIN"),
                                  "name_ko": _s(p.get("NAME_KO")), "polys": polys})
        provinces = []
        for f in self._features("ne_10m_admin_1_states_provinces"):
            p = f["properties"]
            a3 = p.get("adm0_a3")
            iso3 = PROVINCE_COUNTRY.get((a3, _s(p.get("name"))), ADM0_ALIASES.get(a3, a3))
            if iso3 not in ISO3:
                continue
            polys = _polys(f["geometry"])
            if not polys:
                continue
            provinces.append({
                "code": p.get("adm1_code"), "iso3": iso3, "a3": a3, "iso_3166_2": _s(p.get("iso_3166_2")),
                "name": _s(p.get("name")) or _s(p.get("name_en")), "name_en": _s(p.get("name_en")),
                "name_ko": _s(p.get("name_ko")), "name_local": _s(p.get("name_local")), "type_en": _s(p.get("type_en")),
                "type": _s(p.get("type")), "region": _s(p.get("region")), "geonunit": _s(p.get("geonunit")),
                "wikidata": _s(p.get("wikidataid")),
                "label": [wrap_lon(p["longitude"]), p["latitude"]] if p.get("longitude") is not None else None,
                "polys": polys,
            })
        lakes = []
        for f in self._features("ne_10m_lakes"):
            p = f["properties"]
            polys = [pl for pl in _polys(f["geometry"]) if _ring_in_window(pl[0])]
            if polys and (p.get("scalerank") or 0) <= 6:
                lakes.append({"name": _s(p.get("name")), "name_ko": _s(p.get("name_ko")), "rank": p.get("scalerank"), "polys": polys})
        rivers = []
        for f in self._features("ne_10m_rivers_lake_centerlines"):
            p = f["properties"]
            if (p.get("scalerank") or 99) > 9:
                continue
            for line in geojson_lines(f["geometry"]):
                line = _dp(_wrap_ring(line), SIMPLIFY_DEG / 2)
                if len(line) >= 2 and _ring_in_window(line):
                    rivers.append({"name": _s(p.get("name")), "name_ko": _s(p.get("name_ko")), "name_en": _s(p.get("name_en")),
                                   "rank": p.get("scalerank", 10), "featurecla": p.get("featurecla"),
                                   "line": [(round(x, 4), round(y, 4)) for x, y in line]})
        places = []
        for f in self._features("ne_10m_populated_places"):
            p = f["properties"]
            lon, lat = p.get("LONGITUDE"), p.get("LATITUDE")
            if lon is None or not in_window(lon, lat):
                continue
            places.append({
                "name": _s(p.get("NAME")), "name_ko": _s(p.get("NAME_KO")), "name_en": _s(p.get("NAME_EN")),
                "ascii": _s(p.get("NAMEASCII")), "iso3": ADM0_ALIASES.get(p.get("ADM0_A3"), p.get("ADM0_A3")),
                "adm1": _s(p.get("ADM1NAME")), "featurecla": _s(p.get("FEATURECLA")), "pop_max": p.get("POP_MAX"),
                "wikidata": _s(p.get("wikidataid")), "lon": round(wrap_lon(lon), 4), "lat": round(lat, 4),
            })
        print(f"    {len(countries)} countries, {len(provinces)} provinces, {len(lakes)} lakes, {len(rivers)} river lines, "
              f"{len(places)} places in the window")
        return {
            "vintage": f"Natural Earth {TAG} (1:10m)",
            "_files": [self._path(n) for n in self.FILES],
            "countries": countries, "provinces": provinces, "lakes": lakes, "rivers": rivers, "places": places,
        }


class NaturalEarthRoads(Source):
    """Natural Earth 1:10m roads, railroads, ports and airports (tile improvements)."""

    info = SourceInfo(
        id="natural_earth_roads",
        title="Natural Earth 1:10m roads, railroads, ports and airports",
        publisher="Natural Earth",
        homepage="https://www.naturalearthdata.com/",
        license="Public domain",
        description="Expressways, major highways and main railroads as 1:10m line work, plus ports and airports. Shown as "
        "map art (roads and rail between hex centres), not statistics: Natural Earth's line work is generalised, carries no "
        "traffic data, and misses many newer lines (China's high-speed rail network is largely absent). "
        f"Files are pinned to the natural-earth-vector release {TAG}.",
        used_for=["Highways on the map", "Railroads on the map", "Ports", "Airports"],
    )

    FILES = ["ne_10m_roads", "ne_10m_railroads", "ne_10m_ports", "ne_10m_airports"]

    def _path(self, name):
        return f"{TAG}/{name}.geojson"

    def fetch(self, force=False):
        for name in self.FILES:
            self.download(f"{BASE}/{name}.geojson", self._path(name), force=force)

    def process(self):
        roads, rail, ports, airports = [], [], [], []
        for f in load_geojson(self.raw_dir / self._path("ne_10m_roads")):
            p = f["properties"]
            a3 = ADM0_ALIASES.get(p.get("sov_a3"), p.get("sov_a3"))
            if p.get("featurecla") == "Ferry" or p.get("type") == "Ferry Route":
                continue
            lines = [_dp(_wrap_ring(ln), 0.004) for ln in geojson_lines(f["geometry"])]
            lines = [ln for ln in lines if len(ln) >= 2 and _ring_in_window(ln)]
            if not lines:
                continue
            roads.append({
                "iso3": a3, "type": _s(p.get("type")), "level": _s(p.get("level")),
                "name": _s(p.get("name")), "expressway": 1 if p.get("expressway") == 1 else 0,
                "scalerank": p.get("scalerank"),
                "lines": [[(round(x, 4), round(y, 4)) for x, y in ln] for ln in lines],
            })
        for f in load_geojson(self.raw_dir / self._path("ne_10m_railroads")):
            p = f["properties"]
            lines = [_dp(_wrap_ring(ln), 0.004) for ln in geojson_lines(f["geometry"])]
            lines = [ln for ln in lines if len(ln) >= 2 and _ring_in_window(ln)]
            if lines:
                rail.append({"scalerank": p.get("scalerank"), "category": p.get("category"),
                             "lines": [[(round(x, 4), round(y, 4)) for x, y in ln] for ln in lines]})
        for f in load_geojson(self.raw_dir / self._path("ne_10m_ports")):
            p = f["properties"]
            lon, lat = f["geometry"]["coordinates"][:2]
            if in_window(lon, lat):
                ports.append({"name": _s(p.get("name")), "scalerank": p.get("scalerank"), "natlscale": p.get("natlscale"),
                              "website": _s(p.get("website")), "lon": round(wrap_lon(lon), 4), "lat": round(lat, 4)})
        for f in load_geojson(self.raw_dir / self._path("ne_10m_airports")):
            p = f["properties"]
            lon, lat = f["geometry"]["coordinates"][:2]
            if in_window(lon, lat):
                airports.append({"name": _s(p.get("name")), "iata": _s(p.get("iata_code")), "type": _s(p.get("type")),
                                 "scalerank": p.get("scalerank"), "natlscale": p.get("natlscale"),
                                 "wikidata": _s(p.get("wikidataid")), "lon": round(wrap_lon(lon), 4), "lat": round(lat, 4)})
        print(f"    {len(roads)} road features, {len(rail)} rail features, {len(ports)} ports, {len(airports)} airports in the window")
        return {
            "vintage": f"Natural Earth {TAG} (1:10m)",
            "_files": [self._path(n) for n in self.FILES],
            "roads": roads, "rail": rail, "ports": ports, "airports": airports,
        }
