"""DOSE: reported subnational economic output with sector breakdown (agriculture, manufacturing/industry, services)."""

import csv

from ..core.region import CODE_ALIASES, ISO3
from ..core.source import Source, SourceInfo

URL = "https://zenodo.org/records/20035157/files/DOSE_V2.14.csv?download=1"
FILE = "DOSE_V2.14.csv"


def _f(v):
    try:
        return float(v) if v not in (None, "", "NA") else None
    except ValueError:
        return None


class Dose(Source):
    info = SourceInfo(
        id="dose",
        title="DOSE: Global dataset of reported subnational economic output, v2.14",
        publisher="Wenz, Carr, Kögel, Kotz & Kalkuhl (Potsdam Institute for Climate Impact Research), Zenodo record 20035157",
        homepage="https://doi.org/10.1038/s41597-023-02323-8",
        license="CC BY 4.0",
        description="Gross regional product by province/prefecture/region, split into agriculture, manufacturing (industry) "
        "and services, compiled from national statistical offices. Latest year per country: China, Korea, Mongolia and "
        "Russia 2019, Japan 2017; North Korea is not covered. Used only for the sector shares that turn Gold into Food "
        "and Production.",
        used_for=["Food (agriculture's share of GDP) and Production (industry's share) by province"],
    )

    def fetch(self, force=False):
        self.download(URL, FILE, force=force)

    def process(self):
        latest = {}
        with open(self.raw_dir / FILE, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                r["GID_0"] = CODE_ALIASES.get(r["GID_0"], r["GID_0"])
                if r["GID_0"] not in ISO3:
                    continue
                ag, man, serv = _f(r["ag_grp_pc_lcu"]), _f(r["man_grp_pc_lcu"]), _f(r["serv_grp_pc_lcu"])
                if None in (ag, man, serv) or ag + man + serv <= 0:
                    continue
                key = (r["GID_0"], r["GID_1"])
                y = int(r["year"])
                if key in latest and latest[key]["year"] >= y:
                    continue
                tot = ag + man + serv
                latest[key] = {"iso3": r["GID_0"], "gid1": r["GID_1"], "region": r["region"], "year": y,
                               "ag": round(ag / tot, 4), "man": round(man / tot, 4), "serv": round(serv / tot, 4),
                               "pop": _f(r["pop"]), "grp_pc_usd": _f(r["grp_pc_usd"])}
        rows = sorted(latest.values(), key=lambda x: (x["iso3"], x["region"]))
        print(f"    {len(rows)} regions with sector shares")
        return {"vintage": "DOSE v2.14 (latest year per region: 2017-2019)", "_files": [FILE], "regions": rows}
