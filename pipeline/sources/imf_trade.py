"""IMF International Merchandise Trade Statistics (IMTS): bilateral goods exports and imports between the region's
countries (SDMX API). Used where the region profile says TRADE_SOURCE = "imf" (Europe: forty reporters are more than the
UN Comtrade public preview allows in a day)."""

import re

from ..core.region import GROUP_EN, IMF_CODES, TRADE_SOURCE, TRADE_ZONES, raw_rel
from ..core.source import Source, SourceInfo

BASE = "https://api.imf.org/external/sdmx/2.1/data/IMF.STA,IMTS/{rep}.{ind}.{par}.A?startPeriod=2022"
INDICATORS = {"XG_FOB_USD": "X", "MG_CIF_USD": "M"}  # goods exports (FOB) and imports (CIF), US dollars
YEAR = 2024
CHUNK = 10  # reporters per request
IMF = {z: IMF_CODES.get(z, z) for z in TRADE_ZONES}  # map code → IMF code (Palestine PSE, South Sudan SSD)
MAP = {v: k for k, v in IMF.items()}
SERIES = re.compile(r"<Series ([^>]*)>(.*?)</Series>", re.S)
ATTR = re.compile(r'(\w+)="([^"]*)"')


def _chunks():
    zones = list(TRADE_ZONES)
    return [zones[k:k + CHUNK] for k in range(0, len(zones), CHUNK)]


def _file(ind, chunk):
    return raw_rel(f"{YEAR}/{ind}_{chunk[0]}-{chunk[-1]}.xml")


class ImfTrade(Source):
    info = SourceInfo(
        id="imf_trade",
        title="IMF International Merchandise Trade Statistics (IMTS)",
        publisher="International Monetary Fund, Statistics Department",
        homepage="https://data.imf.org/",
        license="IMF terms of use (free reuse with attribution)",
        description=f"Goods exports (FOB) and imports (CIF) in {YEAR} between the {GROUP_EN}, in US dollars, from the IMF's "
        "IMTS dataset (the successor of the Direction of Trade Statistics). Totals only: no breakdown by product.",
        used_for=["Trade routes between the countries"],
    )

    def fetch(self, force=False):
        if TRADE_SOURCE != "imf":
            return  # this region's trade comes from UN Comtrade
        partners = "+".join(IMF[z] for z in TRADE_ZONES)
        for ind in INDICATORS:
            for ch in _chunks():
                self.download(BASE.format(rep="+".join(IMF[z] for z in ch), ind=ind, par=partners), _file(ind, ch), force=force)

    def process(self):
        if TRADE_SOURCE != "imf":
            return {"_files": [], "flows": [], "chapters": [], "year": YEAR}
        flows, files = [], []
        zones = set(TRADE_ZONES)
        for ind, flow in INDICATORS.items():
            for ch in _chunks():
                rel = _file(ind, ch)
                files.append(rel)
                text = (self.raw_dir / rel).read_text(encoding="utf-8")
                for attrs, body in SERIES.findall(text):
                    a = dict(ATTR.findall(attrs))
                    rep, par = MAP.get(a.get("COUNTRY")), MAP.get(a.get("COUNTERPART_COUNTRY"))
                    if rep not in zones or par not in zones or rep == par:
                        continue
                    obs = {int(o["TIME_PERIOD"]): float(o["OBS_VALUE"]) for o in (dict(ATTR.findall(m)) for m in re.findall(r"<Obs ([^>]*)/>", body))
                           if o.get("OBS_VALUE") not in (None, "", "NaN")}
                    years = [y for y in obs if y <= YEAR]
                    if not years:
                        continue
                    y = max(years)
                    flows.append({"reporter": rep, "partner": par, "flow": flow, "usd": obs[y], "year": y})
        reporting = sorted({f["reporter"] for f in flows})
        print(f"    {len(flows)} flows reported by {len(reporting)} countries")
        return {"vintage": f"IMF IMTS {YEAR} (goods, US$)", "_files": files, "year": YEAR, "flows": flows, "chapters": []}
