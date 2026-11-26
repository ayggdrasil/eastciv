"""Wikidata (SPARQL): World Heritage sites, universities, museums, mines, oil and gas fields, military bases."""

import json
import re
import urllib.parse

from ..core.region import wrap_lon
from ..core.source import Source, SourceInfo

ENDPOINT = "https://query.wikidata.org/sparql"
COUNTRY_QID = {"KOR": "Q884", "PRK": "Q423", "CHN": "Q148", "JPN": "Q17", "RUS": "Q159", "MNG": "Q711",
               "HKG": "Q8646", "MAC": "Q14773"}
QID_ISO = {v: ("CHN" if k in ("HKG", "MAC") else k) for k, v in COUNTRY_QID.items()}
AS_OF = "2026-11-26"

LABELS = """
  OPTIONAL { ?item rdfs:label ?ko FILTER(lang(?ko) = "ko") }
  OPTIONAL { ?item rdfs:label ?en FILTER(lang(?en) = "en") }"""

QUERIES = {
    # World Heritage: items with heritage designation (P1435) = World Heritage Site (Q9259) and a World Heritage ID.
    "heritage": """SELECT ?item ?ko ?en ?coord ?whs ?start ?crit ?country WHERE {
  ?item p:P1435 ?st . ?st ps:P1435 wd:Q9259 . OPTIONAL { ?st pq:P580 ?start }
  ?item wdt:P17 ?country . VALUES ?country { %(c)s }
  ?item wdt:P625 ?coord . ?item wdt:P757 ?whs .
  OPTIONAL { ?item wdt:P2614 ?critItem . ?critItem rdfs:label ?crit FILTER(lang(?crit) = "en") }%(labels)s
}""",
    "universities": """SELECT ?item ?ko ?en ?coord ?country ?students ?inception WHERE {
  ?item wdt:P31/wdt:P279* wd:Q3918 . ?item wdt:P17 ?country . VALUES ?country { %(c)s }
  ?item wdt:P625 ?coord . FILTER NOT EXISTS { ?item wdt:P576 [] }
  OPTIONAL { ?item wdt:P2196 ?students } OPTIONAL { ?item wdt:P571 ?inception }%(labels)s
}""",
    "museums": """SELECT ?item ?ko ?en ?coord ?country ?visitors WHERE {
  ?item wdt:P31/wdt:P279* wd:Q33506 . ?item wdt:P17 ?country . VALUES ?country { %(c)s }
  ?item wdt:P625 ?coord . FILTER NOT EXISTS { ?item wdt:P576 [] }
  OPTIONAL { ?item wdt:P1174 ?visitors }%(labels)s
}""",
    # One subclass level only (the full P279* closure times out): mine (Q820477) and its direct subclasses (coal,
    # gold, iron, open-pit ... mines), oil fields (Q211748) and gas fields (Q1349255).
    "mines": """SELECT ?item ?ko ?en ?coord ?country ?type ?typeLabel ?product ?productLabel WHERE {
  VALUES ?country { %(c)s }
  ?item wdt:P17 ?country ; wdt:P625 ?coord ; wdt:P31 ?type .
  { VALUES ?type { wd:Q820477 wd:Q211748 wd:Q1349255 } } UNION { ?type wdt:P279 wd:Q820477 }
  OPTIONAL { ?item wdt:P1056 ?product . ?product rdfs:label ?productLabel FILTER(lang(?productLabel) = "en") }
  OPTIONAL { ?type rdfs:label ?typeLabel FILTER(lang(?typeLabel) = "en") }%(labels)s
}""",
    "military": """SELECT ?item ?ko ?en ?coord ?country ?type ?typeLabel ?operator ?operatorLabel WHERE {
  VALUES ?country { %(c)s }
  ?item wdt:P17 ?country ; wdt:P625 ?coord ; wdt:P31 ?type .
  { VALUES ?type { wd:Q245016 wd:Q1324633 } } UNION { ?type wdt:P279 wd:Q245016 }
  FILTER NOT EXISTS { ?item wdt:P576 [] }
  OPTIONAL { ?item wdt:P137 ?operator . ?operator rdfs:label ?operatorLabel FILTER(lang(?operatorLabel) = "en") }
  OPTIONAL { ?type rdfs:label ?typeLabel FILTER(lang(?typeLabel) = "en") }%(labels)s
}""",
    # Places with >= 40,000 people and a Korean label (no class filter: the matching step prefers settlements whose
    # English name matches the UN city's): Korean names for the map's cities.
    "places": """SELECT ?item ?ko ?en ?coord ?country ?pop WHERE {
  VALUES ?country { %(c)s }
  ?item wdt:P17 ?country ; wdt:P1082 ?pop ; wdt:P625 ?coord . FILTER(?pop >= 40000)
  ?item rdfs:label ?ko FILTER(lang(?ko) = "ko")
  OPTIONAL { ?item rdfs:label ?en FILTER(lang(?en) = "en") }
}""",
}

POINT = re.compile(r"Point\(([-\d.eE]+) ([-\d.eE]+)\)")


def _qid(uri):
    return uri.rsplit("/", 1)[-1] if uri else None


class Wikidata(Source):
    info = SourceInfo(
        id="wikidata",
        title="Wikidata (SPARQL queries)",
        publisher="Wikimedia Foundation and Wikidata contributors",
        homepage="https://www.wikidata.org/",
        license="CC0 1.0 (public domain)",
        description=f"Items with coordinates in the six countries, queried on {AS_OF}: World Heritage sites (heritage "
        "designation Q9259), universities (Q3918 and subclasses), museums (Q33506 and subclasses), mines, oil fields and "
        "gas fields, and military bases (Q245016 and subclasses), with Korean and English labels. Wikidata is edited "
        "by volunteers: coverage is uneven between countries (Japanese museums and Russian universities are listed far "
        "more completely than Chinese or North Korean ones), so counts compare Wikidata coverage as much as reality.",
        used_for=["Wonders (World Heritage sites)", "Science (universities) and Culture (museums) of each city",
                  "Mines and oil/gas fields", "Military bases"],
    )

    def fetch(self, force=False):
        # One query per item type for all eight country codes; the query service may limit clients to ~1 request a
        # minute, so pause between queries and retry on HTTP 429.
        import time
        import urllib.error
        countries = " ".join(f"wd:{q}" for q in COUNTRY_QID.values())
        for name, q in QUERIES.items():
            rel = f"{AS_OF}/{name}.json"
            if (self.raw_dir / rel).exists() and not force:
                continue
            sparql = q % {"c": countries, "labels": LABELS}
            url = f"{ENDPOINT}?format=json&query={urllib.parse.quote(sparql)}"
            for attempt in range(8):
                try:
                    self.download(url, rel, force=force, headers={"Accept": "application/sparql-results+json"})
                    break
                except urllib.error.HTTPError as exc:
                    if exc.code != 429 or attempt == 7:
                        raise
                    print(f"      429 rate limit; waiting 70 s")
                    time.sleep(70)
            time.sleep(65)

    def process(self):
        out, files = {}, []
        for name in QUERIES:
            items = {}
            for iso in ["ALL"]:
                rel = f"{AS_OF}/{name}.json"
                if not (self.raw_dir / rel).exists():
                    print(f"    ! {rel} not fetched yet: {name} left empty")
                    continue
                files.append(rel)
                rows = json.loads((self.raw_dir / rel).read_text())["results"]["bindings"]
                for b in rows:
                    v = {k: x["value"] for k, x in b.items()}
                    qid = _qid(v["item"])
                    m = POINT.match(v.get("coord", ""))
                    if not m:
                        continue
                    lon, lat = float(m.group(1)), float(m.group(2))
                    it = items.get(qid)
                    if it is None:
                        it = items[qid] = {"qid": qid, "iso3": QID_ISO.get(_qid(v.get("country"))),
                                           "ko": v.get("ko"), "en": v.get("en"), "lon": round(wrap_lon(lon), 4), "lat": round(lat, 4)}
                    if "pop" in v:
                        try:
                            it["pop"] = max(it.get("pop", 0), float(v["pop"]))
                        except ValueError:
                            pass
                    for k in ("whs", "start", "students", "inception", "visitors"):
                        if k in v and k not in it:
                            it[k] = v[k]
                    for k, lab in (("crit", "crit"), ("type", "typeLabel"), ("product", "productLabel"), ("operator", "operatorLabel")):
                        if lab in v:
                            it.setdefault(k + "s", [])
                            if v[lab] not in it[k + "s"]:
                                it[k + "s"].append(v[lab])
            out[name] = sorted(items.values(), key=lambda x: x["qid"])
            print(f"    {name}: {len(out[name])} items")
        return {"vintage": f"Wikidata, queried {AS_OF}", "_files": files, "as_of": AS_OF, **out}
