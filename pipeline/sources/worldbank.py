"""World Bank World Development Indicators for the region's countries (plus economies such as Hong Kong and Macau)."""

import json

from ..core.region import EXTRA_ECONOMIES, GROUP_EN, ISO3, WB_CODES, raw_rel
from ..core.source import Source, SourceInfo

COUNTRIES = [c for c in ISO3 + EXTRA_ECONOMIES if WB_CODES.get(c, c)]  # map codes (Natural Earth); None = no WB data
WB = {iso: WB_CODES.get(iso, iso) for iso in COUNTRIES}  # → World Bank codes (Kosovo is XKX)
MAP_CODE = {v: k for k, v in WB.items()}
YEARS = (2010, 2025)
INDICATORS = {
    "NY.GDP.MKTP.CD": "GDP (current US$)",
    "NY.GDP.MKTP.PP.KD": "GDP, PPP (constant 2021 international $)",
    "NY.GDP.PCAP.CD": "GDP per capita (current US$)",
    "SP.POP.TOTL": "Population, total",
    "SP.URB.TOTL.IN.ZS": "Urban population (% of total)",
    "NV.AGR.TOTL.ZS": "Agriculture, forestry, and fishing, value added (% of GDP)",
    "NV.IND.TOTL.ZS": "Industry (including construction), value added (% of GDP)",
    "NV.IND.MANF.ZS": "Manufacturing, value added (% of GDP)",
    "NV.SRV.TOTL.ZS": "Services, value added (% of GDP)",
    "SL.AGR.EMPL.ZS": "Employment in agriculture (% of total employment)",
    "SL.IND.EMPL.ZS": "Employment in industry (% of total employment)",
    "SL.SRV.EMPL.ZS": "Employment in services (% of total employment)",
    "SL.TLF.TOTL.IN": "Labor force, total",
    "SL.UEM.TOTL.ZS": "Unemployment, total (% of labor force)",
    "GB.XPD.RSDV.GD.ZS": "Research and development expenditure (% of GDP)",
    "SP.POP.SCIE.RD.P6": "Researchers in R&D (per million people)",
    "IP.PAT.RESD": "Patent applications, residents",
    "IP.JRN.ARTC.SC": "Scientific and technical journal articles",
    "SE.TER.ENRR": "School enrollment, tertiary (% gross)",
    "SP.DYN.LE00.IN": "Life expectancy at birth, total (years)",
    "SP.DYN.TFRT.IN": "Fertility rate, total (births per woman)",
    "SP.POP.0014.TO.ZS": "Population ages 0-14 (% of total population)",
    "SP.POP.1564.TO.ZS": "Population ages 15-64 (% of total population)",
    "SP.POP.65UP.TO.ZS": "Population ages 65 and above (% of total population)",
    "MS.MIL.XPND.CD": "Military expenditure (current USD)",
    "MS.MIL.XPND.GD.ZS": "Military expenditure (% of GDP)",
    "MS.MIL.TOTL.P1": "Armed forces personnel, total",
    "ST.INT.ARVL": "International tourism, number of arrivals",
    "ST.INT.RCPT.CD": "International tourism, receipts (current US$)",
    "NE.EXP.GNFS.CD": "Exports of goods and services (current US$)",
    "NE.IMP.GNFS.CD": "Imports of goods and services (current US$)",
    "EG.ELC.NUCL.ZS": "Electricity production from nuclear sources (% of total)",
    "EG.USE.PCAP.KG.OE": "Energy use (kg of oil equivalent per capita)",
    "EN.GHG.CO2.PC.CE.AR5": "Carbon dioxide (CO2) emissions excluding LULUCF per capita (t CO2e/capita)",
    "AG.LND.FRST.ZS": "Forest area (% of land area)",
    "AG.LND.ARBL.ZS": "Arable land (% of land area)",
    "IT.NET.USER.ZS": "Individuals using the Internet (% of population)",
    "SI.POV.GINI": "Gini index",
}


class WorldBank(Source):
    info = SourceInfo(
        id="worldbank",
        title="World Development Indicators",
        publisher="The World Bank",
        homepage="https://data.worldbank.org/",
        license="CC BY 4.0",
        description="National figures (GDP in current US$ and PPP, population, sector shares of output and jobs, research, "
        f"health, military spending and personnel, tourism, trade) for the {GROUP_EN}" + (" and for Hong Kong and Macau" if EXTRA_ECONOMIES else "")
        + f", {YEARS[0]}-{YEARS[1]}, from the World Bank API. Some countries (North Korea above all) publish little.",
        used_for=["Country panels and the nations table", "Nominal GDP next to the map's PPP Gold", "Military, research and tourism figures"],
    )

    def fetch(self, force=False):
        for code in INDICATORS:
            url = (f"https://api.worldbank.org/v2/country/{';'.join(WB[i] for i in COUNTRIES)}/indicator/{code}"
                   f"?format=json&date={YEARS[0]}:{YEARS[1]}&per_page=5000")
            self.download(url, raw_rel(f"{code}.json"), force=force)

    def process(self):
        out = {iso: {} for iso in COUNTRIES}
        files = []
        for code, label in INDICATORS.items():
            rel = raw_rel(f"{code}.json")
            files.append(rel)
            data = json.loads((self.raw_dir / rel).read_text())
            rows = data[1] if isinstance(data, list) and len(data) > 1 and data[1] else []
            for r in rows:
                iso = MAP_CODE.get(r["countryiso3code"] or r.get("country", {}).get("id"), r["countryiso3code"])
                if iso in out and r["value"] is not None:
                    out[iso].setdefault(code, {})[r["date"]] = r["value"]
        latest = {}
        for iso, inds in out.items():
            latest[iso] = {}
            for code, series in inds.items():
                y = max(series)
                latest[iso][code] = {"year": int(y), "value": series[y]}
        return {"vintage": f"World Bank WDI via API ({YEARS[0]}-{YEARS[1]})", "_files": files,
                "indicators": INDICATORS, "series": out, "latest": latest}
