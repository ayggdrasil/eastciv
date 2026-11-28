"""USGS ANSS Comprehensive Catalog: earthquakes of magnitude 5 and above since 1976 in the map window."""

import csv

from ..core.region import LAT, QUAKE_PERIODS, lon_pieces, raw_rel, wrap_lon
from ..core.source import Source, SourceInfo

MIN_MAG = 5.0
PERIODS = QUAKE_PERIODS or [(1976, 1990), (1990, 2000), (2000, 2008), (2008, 2016), (2016, 2026)]
AS_OF = "2026-11-25"
LON_PIECES = lon_pieces()


def _url(y0, y1, lon):
    end = f"{y1}-01-01" if y1 < 2026 else AS_OF
    return ("https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&orderby=time-asc"
            f"&starttime={y0}-01-01&endtime={end}&minmagnitude={MIN_MAG}"
            f"&minlatitude={LAT[0]}&maxlatitude={LAT[1]}&minlongitude={lon[0]}&maxlongitude={lon[1]}&limit=20000")


def _file(y0, y1, lon):
    return raw_rel(f"quakes_M{MIN_MAG:g}_{y0}_{y1}_lon{lon[0]:g}_{lon[1]:g}.csv")


class UsgsQuakes(Source):
    info = SourceInfo(
        id="usgs_quakes",
        title="ANSS Comprehensive Earthquake Catalog (ComCat)",
        publisher="U.S. Geological Survey, Earthquake Hazards Program",
        homepage="https://earthquake.usgs.gov/data/comcat/",
        license="Public domain (U.S. Government work)",
        description=f"Every earthquake of magnitude {MIN_MAG:g} or more from 1976 to {AS_OF} in the map window, with its "
        "epicentre, depth and magnitude. Global catalogues are complete for this size of quake in the region.",
        used_for=["Earthquakes lens", "Strongest quakes in the hazards panel"],
    )

    def fetch(self, force=False):
        for y0, y1 in PERIODS:
            for lon in LON_PIECES:
                self.download(_url(y0, y1, lon), _file(y0, y1, lon), force=force)

    def process(self):
        quakes, files = [], []
        for y0, y1 in PERIODS:
            for lon in LON_PIECES:
                name = _file(y0, y1, lon)
                files.append(name)
                with open(self.raw_dir / name, newline="", encoding="utf-8") as f:
                    for r in csv.DictReader(f):
                        if r.get("type", "earthquake") != "earthquake":
                            continue
                        quakes.append({"t": r["time"][:10], "lat": float(r["latitude"]), "lon": round(wrap_lon(float(r["longitude"])), 3),
                                       "depth": float(r["depth"]) if r["depth"] else None, "mag": float(r["mag"]),
                                       "place": r.get("place") or None, "id": r["id"]})
        print(f"    {len(quakes)} earthquakes M{MIN_MAG:g}+")
        return {"vintage": f"USGS ComCat, M{MIN_MAG:g}+, 1976-{AS_OF}", "_files": files, "min_mag": MIN_MAG,
                "years": [1976, int(AS_OF[:4])], "as_of": AS_OF, "quakes": quakes}
