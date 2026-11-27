"""UN World Urbanization Prospects 2025: cities (Degree of Urbanisation), population 1975-2050."""

import csv
import gzip

from ..core.region import ADM0_ALIASES, ISO3, WB_CODES, wrap_lon

CODE_ALIASES = {v: k for k, v in WB_CODES.items()}  # XKX → KOS
from ..core.source import Source, SourceInfo

URL = "https://population.un.org/wup/assets/Download/Cities/WUP2025-DB-DEGURBA-Cities-Population-Surface-Data.csv.gz"
FILE = "WUP2025-DB-DEGURBA-Cities-Population-Surface-Data.csv.gz"
YEARS = range(2015, 2031)
YEAR = 2025
MIN_POP_2025 = 50_000


class WupCities(Source):
    info = SourceInfo(
        id="wup_cities",
        title="World Urbanization Prospects 2025: cities",
        publisher="United Nations, Department of Economic and Social Affairs, Population Division",
        homepage="https://population.un.org/wup/",
        license="CC BY 3.0 IGO",
        description="Every city of the world as delineated by the Degree of Urbanisation (contiguous dense built-up cells of "
        "at least 50,000 people, from the GHSL grids), with its population, area and built-up area for each year 1975-2050. "
        "These cities are urban agglomerations, not municipalities: 'Seoul' includes Incheon and much of Gyeonggi, "
        "'Guangzhou' includes Foshan. Years after the base data are UN estimates and projections.",
        used_for=["The map's cities (all with ≥ 200,000 people in 2025)", "City population, area and growth"],
    )

    def fetch(self, force=False):
        self.download(URL, FILE, force=force, expect_binary=True)

    def process(self):
        cities = {}
        with gzip.open(self.raw_dir / FILE, "rt", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                iso = ADM0_ALIASES.get(r["ISO3_Code"], CODE_ALIASES.get(r["ISO3_Code"], r["ISO3_Code"]))
                if iso not in ISO3:
                    continue
                y = int(r["Year"])
                if y not in YEARS:
                    continue
                code = r["City_Code"]
                c = cities.setdefault(code, {"code": code, "iso3": iso, "a3": r["ISO3_Code"], "name": r["City_Name"],
                                             "capital": r["Capital"] == "1", "plausibility": r["Pop_plausibility"], "pop": {}})
                num = lambda k: float(r[k]) if r.get(k) not in (None, "", "NA") else None
                pop = num("Pop")
                c["pop"][str(y)] = round(pop * 1000) if pop is not None else None
                if y == YEAR:
                    c.update(lat=round(float(r["PWCent_Latitude"]), 4), lon=round(wrap_lon(float(r["PWCent_Longitude"])), 4),
                             area_km2=num("AREA_km2"), bu_km2=num("BU_km2"), plausibility=r["Pop_plausibility"])
        out = [c for c in cities.values() if (c["pop"].get(str(YEAR)) or 0) >= MIN_POP_2025 and "lat" in c]
        out.sort(key=lambda c: -c["pop"][str(YEAR)])
        print(f"    {len(out)} cities with ≥ {MIN_POP_2025:,} people in {YEAR}")
        return {"vintage": "UN WUP 2025 (Degree of Urbanisation cities)", "_files": [FILE], "year": YEAR, "cities": out}
