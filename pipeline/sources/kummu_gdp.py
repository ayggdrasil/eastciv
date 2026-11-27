"""Kummu et al. downscaled GDP (PPP): total GDP per 5 arc-minute cell and admin-1 GDP per capita, 1990-2024."""

import csv

import numpy as np

from ..core.paths import INTERIM
from ..core.region import EXTRA_ECONOMIES, ISO3
from ..core.source import Source, SourceInfo
from ._raster import read_region

REC = "https://zenodo.org/records/18429133/files"
RASTER = "rast_gdpTot_1990_2024_5arcmin.tif"
ADM1 = "tabulated_adm1_gdp_perCapita.csv"
ADM0 = "tabulated_adm0_gdp_perCapita.csv"
FIRST_YEAR, YEAR, BASE_YEAR = 1990, 2024, 2014


class KummuGdp(Source):
    info = SourceInfo(
        id="kummu_gdp",
        title="Downscaled gridded GDP per capita (PPP), 1990-2024",
        publisher="Kummu, Kosonen & Masoumzadeh Sayyar (Aalto University), Scientific Data 12:178 (2025), Zenodo record 18429133",
        homepage="https://doi.org/10.1038/s41597-025-04487-x",
        license="CC BY 4.0",
        description="Reported subnational GDP per capita (admin 1, e.g. Chinese provinces, Japanese prefectures, Russian "
        "regions) downscaled to admin 2 and multiplied by gridded population: total GDP per 5′ cell in constant 2021 "
        "international dollars (PPP). North Korea is reported only nationally. Used as the map's Gold.",
        used_for=["Gold (GDP, PPP) of every hex, city, province and country", "GDP per capita lens", "Economic growth lens (2014→2024)"],
    )

    def fetch(self, force=False):
        for f in (RASTER, ADM1, ADM0):
            self.download(f"{REC}/{f}?download=1", f, force=force)

    def process(self):
        import rasterio
        with rasterio.open(self.raw_dir / RASTER) as ds:
            band = YEAR - FIRST_YEAR + 1
            if ds.count < band:
                raise RuntimeError(f"{RASTER}: {ds.count} bands, expected ≥ {band}")
            desc = ds.descriptions
            a, west, north, px = read_region(ds, band, 1, "sum")
            b, *_ = read_region(ds, BASE_YEAR - FIRST_YEAR + 1, 1, "sum")
        print(f"    bands {ds.count}, using band {band} ({desc[band - 1] if desc else '?'}); {a.shape}, "
              f"window total {a.sum() / 1e12:.2f} T int$")
        path = INTERIM / "kummu_gdp.npz"
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, west=west, north=north, px=px, gdp=a.astype(np.float64), gdp_base=b.astype(np.float64))
        adm1 = []
        with open(self.raw_dir / ADM1, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["iso3"] in ISO3 or r["iso3"] in EXTRA_ECONOMIES:
                    adm1.append({"id": r["GID_nmbr"], "iso3": r["iso3"], "name": r["Subnat"],
                                 "pc": {y: (float(r[str(y)]) if r.get(str(y)) not in (None, "", "NA") else None)
                                        for y in range(2010, YEAR + 1)}})
        adm0 = {}
        with open(self.raw_dir / ADM0, newline="", encoding="utf-8") as f:
            rd = csv.DictReader(f)
            for r in rd:
                iso = r.get("iso3") or r.get("GID_0")
                if iso in ISO3 or iso in EXTRA_ECONOMIES:
                    adm0[iso] = {y: (float(r[str(y)]) if r.get(str(y)) not in (None, "", "NA") else None) for y in range(2010, YEAR + 1)}
        return {"vintage": f"Kummu et al. 2025 (v4, 1990-{YEAR}), {YEAR}, constant 2021 int$ (PPP)", "_files": [RASTER, ADM1, ADM0],
                "npz": str(path), "year": YEAR, "base_year": BASE_YEAR, "adm1": adm1, "adm0": adm0}
