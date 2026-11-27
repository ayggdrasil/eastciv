"""WRI Global Power Plant Database v1.3."""

import csv
import io
import zipfile

from ..core.region import ADM0_ALIASES, CODE_ALIASES, ISO3, wrap_lon
from ..core.source import Source, SourceInfo

URL = "https://wri-dataportal-prod.s3.amazonaws.com/manual/global_power_plant_database_v_1_3.zip"
FILE = "global_power_plant_database_v_1_3.zip"


class WriPower(Source):
    info = SourceInfo(
        id="wri_power",
        title="Global Power Plant Database v1.3",
        publisher="World Resources Institute (WRI), with Google, KTH and others",
        homepage="https://datasets.wri.org/dataset/globalpowerplantdatabase",
        license="CC BY 4.0",
        description="About 35,000 power plants worldwide with their capacity (MW), primary fuel and location, compiled from "
        "national data and commercial and open sources. Last updated in 2021: plants built since (much of China's recent "
        "solar and wind) are missing, and small plants are thin in some countries.",
        used_for=["Power plants on the map (nuclear, hydro, coal, gas, oil, wind, solar, geothermal)", "Energy by province"],
    )

    def fetch(self, force=False):
        self.download(URL, FILE, force=force, expect_binary=True)

    def process(self):
        plants = []
        with zipfile.ZipFile(self.raw_dir / FILE) as z:
            name = next(n for n in z.namelist() if n.endswith("global_power_plant_database.csv"))
            with z.open(name) as f:
                for r in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8")):
                    iso = ADM0_ALIASES.get(r["country"], CODE_ALIASES.get(r["country"], r["country"]))
                    if iso not in ISO3:
                        continue
                    try:
                        mw = float(r["capacity_mw"])
                        lat, lon = float(r["latitude"]), float(r["longitude"])
                    except ValueError:
                        continue
                    plants.append({"id": r["gppd_idnr"], "iso3": iso, "name": r["name"], "mw": mw, "fuel": r["primary_fuel"],
                                   "other_fuel": r["other_fuel1"] or None, "year": float(r["commissioning_year"]) if r["commissioning_year"] else None,
                                   "owner": r["owner"] or None, "lat": lat, "lon": round(wrap_lon(lon), 4)})
        print(f"    {len(plants)} plants in the region")
        return {"vintage": "WRI Global Power Plant Database v1.3 (2021)", "_files": [FILE], "plants": plants}
