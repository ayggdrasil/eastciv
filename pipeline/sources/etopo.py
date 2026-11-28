import csv

from ..core.region import ETOPO_STRIDE, LAT, lon_pieces, wrap_lon
from ..core.source import Source, SourceInfo

# ETOPO1 (1 arc-minute) via NOAA ERDDAP. Sampled every 5th point in latitude (~9 km) and, so samples stay roughly
# square as meridians converge, every 5th / 8th / 14th point in longitude south of 50°N / 50-66°N / north of 66°N.
# Chukotka lies east of 180°: each band is fetched in two longitude pieces (15..180 and -180..-165).
_ALL_BANDS = [((-90.0, 49.99), 5), ((50.0, 65.99), 8), ((66.0, 90.0), 14)]
# The world map samples twice as sparsely (ETOPO_STRIDE 10: ~18 km, enough for 50 km hexes).
_ALL_BANDS = [(b, s * ETOPO_STRIDE // 5) for b, s in _ALL_BANDS]
BANDS = [((max(lo, LAT[0]), min(hi, LAT[1])), s) for (lo, hi), s in _ALL_BANDS if hi >= LAT[0] and lo <= LAT[1]]
LON_PIECES = lon_pieces(179.99)
STRIDE_LAT = ETOPO_STRIDE


def _url(lat, lon, slon):
    return (
        "https://coastwatch.pfeg.noaa.gov/erddap/griddap/etopo180.csv"
        f"?altitude%5B({lat[0]}):{STRIDE_LAT}:({lat[1]})%5D%5B({lon[0]}):{slon}:({lon[1]})%5D"
    )


def _file(lat, lon, slon):
    return f"etopo_lat{lat[0]:g}_{lat[1]:g}_lon{lon[0]:g}_{lon[1]:g}_s{STRIDE_LAT}x{slon}.csv"


def _parts():
    return [(lat, lon, slon) for lat, slon in BANDS for lon in LON_PIECES]


class Etopo(Source):
    info = SourceInfo(
        id="etopo",
        title="ETOPO1 global relief model",
        publisher="NOAA National Centers for Environmental Information (via ERDDAP)",
        homepage="https://www.ncei.noaa.gov/products/etopo-global-relief-model",
        license="Public domain (U.S. Government work)",
        description="Land elevation and ocean depth, sampled every ~7-9 km. Each hex's relief (flat, hills, mountains, "
        "peaks) comes from the mean and roughness (standard deviation) of the land samples inside it.",
        used_for=["Relief (hills, mountains)", "Hill-shading", "Ocean depth", "Elevation lens"],
    )

    def fetch(self, force=False):
        for lat, lon, slon in _parts():
            self.download(_url(lat, lon, slon), _file(lat, lon, slon), force=force)

    def process(self):
        lat, lon, alt = [], [], []
        files = []
        for la_, lo_, slon in _parts():
            name = _file(la_, lo_, slon)
            files.append(name)
            with open(self.raw_dir / name, newline="") as f:
                rows = csv.reader(f)
                next(rows), next(rows)  # header + units
                for la, lo, al in rows:
                    if al == "NaN":
                        continue
                    x = float(lo)
                    lat.append(round(float(la), 4))
                    lon.append(round(wrap_lon(x), 4))
                    alt.append(int(float(al)))
        print(f"    {len(alt)} elevation samples")
        return {"vintage": "ETOPO1, 1 arc-minute, sampled every ~7-9 km", "_files": files, "lat": lat, "lon": lon, "alt": alt}
