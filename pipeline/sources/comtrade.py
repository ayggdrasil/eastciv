"""UN Comtrade: goods trade between the six countries (and Hong Kong), annual totals and HS chapters."""

import json

from ..core.source import Source, SourceInfo

M49 = {"KOR": 410, "PRK": 408, "CHN": 156, "JPN": 392, "RUS": 643, "MNG": 496, "HKG": 344}
ISO = {v: k for k, v in M49.items()}
REPORTERS = ["KOR", "CHN", "JPN", "MNG", "HKG"]  # Russia stopped publishing detailed trade in 2022; North Korea never has
YEAR = 2024
BASE = "https://comtradeapi.un.org/public/v1/preview/C/A/HS"


def _url(rep, cmd="TOTAL", partners=None):
    partners = partners or [M49[i] for i in M49 if i != rep]
    return (f"{BASE}?reporterCode={M49[rep]}&period={YEAR}&partnerCode={','.join(map(str, partners))}"
            f"&flowCode=X,M&cmdCode={cmd}")


class Comtrade(Source):
    info = SourceInfo(
        id="comtrade",
        title=f"UN Comtrade: merchandise trade {YEAR}",
        publisher="United Nations Statistics Division (UN Comtrade, public API)",
        homepage="https://comtradeplus.un.org/",
        license="UN Comtrade terms of use (free public data; attribution)",
        description=f"Goods exports and imports in {YEAR} as reported by South Korea, China, Japan, Mongolia and Hong Kong to "
        "each other and to Russia and North Korea, in current US dollars, with the HS chapters (2-digit) of each flow. "
        "Russia and North Korea publish no current detailed figures, so their trade is seen through their partners' "
        "reports (mirror statistics); trade between the two Koreas is not international trade in these figures.",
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

    def fetch(self, force=False):
        for rep in REPORTERS:
            self._get(_url(rep), f"{YEAR}/{rep}_total.json", force)
            for p in M49:
                if p != rep:
                    self._get(_url(rep, "AG2", [M49[p]]), f"{YEAR}/{rep}_{p}_ag2.json", force)

    def process(self):
        flows, chapters, files = [], [], []
        for rep in REPORTERS:
            rel = f"{YEAR}/{rep}_total.json"
            files.append(rel)
            for r in json.loads((self.raw_dir / rel).read_text()).get("data", []):
                if r.get("partner2Code") not in (0, None) or r.get("motCode") not in (0, None) or r.get("customsCode") not in ("C00", None):
                    continue
                flows.append({"reporter": rep, "partner": ISO.get(r["partnerCode"]), "flow": r["flowCode"], "usd": r["primaryValue"],
                              "year": r["refYear"]})
            for p in M49:
                if p == rep:
                    continue
                rel = f"{YEAR}/{rep}_{p}_ag2.json"
                files.append(rel)
                for r in json.loads((self.raw_dir / rel).read_text()).get("data", []):
                    if r.get("partner2Code") not in (0, None) or r.get("motCode") not in (0, None) or r.get("customsCode") not in ("C00", None):
                        continue
                    chapters.append({"reporter": rep, "partner": p, "flow": r["flowCode"], "hs": r["cmdCode"], "usd": r["primaryValue"]})
        print(f"    {len(flows)} total flows, {len(chapters)} chapter rows")
        return {"vintage": f"UN Comtrade {YEAR} (reported by KOR, CHN, JPN, MNG, HKG)", "_files": files, "year": YEAR,
                "flows": flows, "chapters": chapters}
