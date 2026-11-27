"""UN Comtrade: goods trade between the region's countries, annual totals and HS chapters."""

import json

from ..core.region import COMTRADE_REPORTERS, GROUP_EN, LEGACY_RAW, TRADE_CHAPTER_PAIRS, TRADE_SOURCE, TRADE_ZONES
from ..core.source import Source, SourceInfo

# Comtrade's reporter/partner codes (UN M49, with Comtrade's own codes for France 251, Norway 579, Switzerland 757 and
# India 699). Kosovo has none.
CODE = {
    "KOR": 410, "PRK": 408, "CHN": 156, "JPN": 392, "RUS": 643, "MNG": 496, "HKG": 344,
    "VNM": 704, "LAO": 418, "KHM": 116, "THA": 764, "MMR": 104, "MYS": 458, "SGP": 702, "IDN": 360, "BRN": 96, "PHL": 608,
    "TLS": 626,
    "IND": 699, "PAK": 586, "BGD": 50, "NPL": 524, "BTN": 64, "LKA": 144, "MDV": 462, "AFG": 4,
    "AUT": 40, "BEL": 56, "BGR": 100, "HRV": 191, "CYP": 196, "CZE": 203, "DNK": 208, "EST": 233, "FIN": 246, "FRA": 251,
    "DEU": 276, "GRC": 300, "HUN": 348, "IRL": 372, "ITA": 380, "LVA": 428, "LTU": 440, "LUX": 442, "MLT": 470, "NLD": 528,
    "POL": 616, "PRT": 620, "ROU": 642, "SVK": 703, "SVN": 705, "ESP": 724, "SWE": 752, "GBR": 826, "NOR": 579, "CHE": 757,
    "ISL": 352, "UKR": 804, "BLR": 112, "MDA": 498, "SRB": 688, "BIH": 70, "MNE": 499, "MKD": 807, "ALB": 8,
}
ZONES = [z for z in TRADE_ZONES if z in CODE]
M49 = {z: CODE[z] for z in ZONES}
ISO = {v: k for k, v in M49.items()}
REPORTERS = [r for r in COMTRADE_REPORTERS if r in CODE]
YEAR = 2024
BASE = "https://comtradeapi.un.org/public/v1/preview/C/A/HS"


def _url(rep, cmd="TOTAL", partners=None):
    partners = partners or [M49[i] for i in M49 if i != rep]
    return (f"{BASE}?reporterCode={M49[rep]}&period={YEAR}&partnerCode={','.join(map(str, partners))}"
            f"&flowCode=X,M&cmdCode={cmd}")


def _total_file(rep):
    # Reporter totals depend on the partner set, so they are kept per region; chapter files (one reporter-partner pair)
    # are shared between regions.
    return f"{YEAR}/{rep}_total.json" if LEGACY_RAW else f"{YEAR}/{rep}_total_{'-'.join(sorted(ZONES))[:40]}.json"


def _rows(data):
    for r in data.get("data", []):
        if r.get("partner2Code") not in (0, None) or r.get("motCode") not in (0, None) or r.get("customsCode") not in ("C00", None):
            continue
        yield r


class Comtrade(Source):
    info = SourceInfo(
        id="comtrade",
        title=f"UN Comtrade: merchandise trade {YEAR}",
        publisher="United Nations Statistics Division (UN Comtrade, public API)",
        homepage="https://comtradeplus.un.org/",
        license="UN Comtrade terms of use (free public data; attribution)",
        description=f"Goods exports and imports in {YEAR} reported by the {GROUP_EN} to each other, in current US dollars, with "
        "the HS chapters (2-digit) of the largest flows. Countries that publish no current figures (North Korea, Russia since "
        "2022, some smaller economies) are seen through their partners' reports (mirror statistics).",
        used_for=["Trade routes between the countries", "Top traded goods"],
    )

    def _get(self, url, rel, force):
        """The public preview API allows about one request a second: pause, and back off on HTTP 429."""
        import time
        import urllib.error
        if (self.raw_dir / rel).exists() and not force:
            return
        for attempt in range(6):
            time.sleep(1.5)
            try:
                self.download(url, rel, force=force)
                return
            except urllib.error.HTTPError as exc:
                if exc.code != 429 or attempt == 5:
                    raise
                time.sleep(10 * (attempt + 1))

    def _pairs(self):
        """(reporter, partner) pairs whose HS chapters are fetched: all of them, or only the largest pairs."""
        all_pairs = [(r, p) for r in REPORTERS for p in M49 if p != r]
        if TRADE_CHAPTER_PAIRS is None:
            return all_pairs
        size = {}
        for rep in REPORTERS:
            path = self.raw_dir / _total_file(rep)
            if not path.exists():
                continue
            for r in _rows(json.loads(path.read_text())):
                p = ISO.get(r["partnerCode"])
                if p:
                    key = tuple(sorted((rep, p)))
                    size[key] = max(size.get(key, 0), 0) + (r["primaryValue"] or 0)
        top = sorted(size, key=lambda k: -size[k])[:TRADE_CHAPTER_PAIRS]
        out = []
        for a, b in top:  # one side's report is enough: the larger reporter (the first one that reports)
            rep, par = (a, b) if a in REPORTERS else (b, a)
            out.append((rep, par))
        return out

    def fetch(self, force=False):
        if TRADE_SOURCE != "comtrade":
            return  # this region's trade comes from the IMF (sources/imf_trade.py)
        for rep in REPORTERS:
            self._get(_url(rep), _total_file(rep), force)
        for rep, p in self._pairs():
            self._get(_url(rep, "AG2", [M49[p]]), f"{YEAR}/{rep}_{p}_ag2.json", force)

    def process(self):
        flows, chapters, files = [], [], []
        if TRADE_SOURCE != "comtrade":
            return {"_files": [], "year": YEAR, "flows": [], "chapters": []}
        for rep in REPORTERS:
            rel = _total_file(rep)
            if not (self.raw_dir / rel).exists():
                continue
            files.append(rel)
            for r in _rows(json.loads((self.raw_dir / rel).read_text())):
                flows.append({"reporter": rep, "partner": ISO.get(r["partnerCode"]), "flow": r["flowCode"], "usd": r["primaryValue"],
                              "year": r["refYear"]})
        for rep, p in self._pairs():
            rel = f"{YEAR}/{rep}_{p}_ag2.json"
            if not (self.raw_dir / rel).exists():
                continue
            files.append(rel)
            for r in _rows(json.loads((self.raw_dir / rel).read_text())):
                chapters.append({"reporter": rep, "partner": p, "flow": r["flowCode"], "hs": r["cmdCode"], "usd": r["primaryValue"]})
        seen = {f["reporter"] for f in flows}
        reporting = [r for r in REPORTERS if r in seen]
        print(f"    {len(flows)} total flows, {len(chapters)} chapter rows; reporting: {', '.join(reporting)}")
        return {"vintage": f"UN Comtrade {YEAR} (reported by {', '.join(reporting)})", "_files": files, "year": YEAR,
                "flows": flows, "chapters": chapters}
