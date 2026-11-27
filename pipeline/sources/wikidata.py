"""Wikidata (SPARQL): World Heritage sites, universities, museums, mines, oil and gas fields, military bases, places."""

import json
import re
import urllib.parse

from ..core.region import ADM0_ALIASES, EXTRA_ECONOMIES, GROUP_EN, ISO3, LEGACY_RAW, REGION, WIKIDATA_AS_OF, WIKIDATA_CHUNK, WIKIDATA_QIDS, wrap_lon
from ..core.source import Source, SourceInfo

WDQS = "https://query.wikidata.org/sparql"
# QLever (University of Freiburg) serves a recent Wikidata dump and answers these queries in seconds where the query
# service times out. The first map was queried on WDQS; later maps ask QLever first and WDQS if QLever fails.
QLEVER = "https://qlever.cs.uni-freiburg.de/api/wikidata"
AS_OF = WIKIDATA_AS_OF
PREFIXES = """PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX p: <http://www.wikidata.org/prop/>
PREFIX ps: <http://www.wikidata.org/prop/statement/>
PREFIX pq: <http://www.wikidata.org/prop/qualifier/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
"""


def _country_qids() -> dict[str, str]:
    """Map codes (members, the units aliased to them, extra economies) → Wikidata QIDs, from Natural Earth's admin-0."""
    from ..core.geo import load_geojson
    from ..core.paths import RAW
    want = set(ISO3) | set(EXTRA_ECONOMIES) | {a for a, iso in ADM0_ALIASES.items() if iso in ISO3}
    out = {}
    for f in load_geojson(RAW / "natural_earth" / "v5.1.2" / "ne_10m_admin_0_countries.geojson"):
        pr = f["properties"]
        if pr.get("ADM0_A3") in want and pr.get("WIKIDATAID"):
            out[pr["ADM0_A3"]] = WIKIDATA_QIDS.get(pr["ADM0_A3"], pr["WIKIDATAID"])
    return out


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


POINT = re.compile(r"Point\(([-\d.eE]+) ([-\d.eE]+)\)", re.I)  # WDQS writes Point(...), QLever POINT(...)


def _qid(uri):
    return uri.rsplit("/", 1)[-1] if uri else None


def _chunks(name: str, codes: list[str]) -> list[list[str]]:
    n = WIKIDATA_CHUNK.get(name) or len(codes)
    return [codes[k:k + n] for k in range(0, len(codes), n)]


def _rel(name: str, chunk: list[str], whole: bool) -> str:
    if LEGACY_RAW:
        return f"{AS_OF}/{name}.json"
    return f"{REGION}/{AS_OF}/{name}.json" if whole else f"{REGION}/{AS_OF}/{name}_{'-'.join(chunk)}.json"


def _plan(qids: dict) -> list[tuple[str, list[str], str]]:
    """(query name, map codes, raw file) for every query to run."""
    out = []
    # Units that are only map aliases (Åland) carry their country's P17 in Wikidata: no query of their own. Economies
    # listed separately (Hong Kong, Macau) are queried too.
    order = ISO3 + [e for e in EXTRA_ECONOMIES if e not in ISO3]
    codes = [c for c in order if c in qids]
    for name in QUERIES:
        chunks = _chunks(name, codes)
        for ch in chunks:
            out.append((name, ch, _rel(name, ch, len(chunks) == 1)))
    return out


class Wikidata(Source):
    info = SourceInfo(
        id="wikidata",
        title="Wikidata (SPARQL queries)",
        publisher="Wikimedia Foundation and Wikidata contributors",
        homepage="https://www.wikidata.org/",
        license="CC0 1.0 (public domain)",
        description=f"Items with coordinates in the {GROUP_EN}, queried on {AS_OF}: World Heritage sites (heritage "
        "designation Q9259), universities (Q3918 and subclasses), museums (Q33506 and subclasses), mines, oil fields and "
        "gas fields, military bases (Q245016 and subclasses) and places of 40,000+ people, with Korean and English labels. "
        "Wikidata is edited by volunteers: coverage is uneven between countries, so counts compare Wikidata coverage as "
        "much as reality. " + ("Queried on the Wikidata Query Service." if LEGACY_RAW else
        "Queried on QLever (University of Freiburg), which serves a recent Wikidata dump; the Wikidata Query Service "
        "is the fallback."),
        used_for=["Wonders (World Heritage sites)", "Science (universities) and Culture (museums) of each city",
                  "Mines and oil/gas fields", "Military bases", "Korean city names"],
    )

    def fetch(self, force=False):
        # The query service limits clients (HTTP 429 with Retry-After); heavy queries are split by country (the
        # region profile's WIKIDATA_CHUNK) and a query that times out (5xx) is retried on QLever.
        import time
        import urllib.error
        qids = _country_qids()
        for name, chunk, rel in _plan(qids):
            if (self.raw_dir / rel).exists() and not force:
                continue
            sparql = PREFIXES + QUERIES[name] % {"c": " ".join(f"wd:{qids[c]}" for c in chunk), "labels": LABELS}
            q = urllib.parse.quote(sparql)
            hdr = {"Accept": "application/sparql-results+json"}
            print(f"    {name} {','.join(chunk) if len(chunk) < 6 else f'{len(chunk)} countries'}")
            if not LEGACY_RAW:
                done = False
                for attempt in range(6):
                    try:
                        self.download(f"{QLEVER}?query={q}", rel, force=force, headers=hdr)
                        done = True
                        break
                    except urllib.error.HTTPError as exc:
                        if exc.code != 429 or attempt == 5:
                            print(f"      QLever failed ({exc}); asking the Wikidata Query Service")
                            break
                        wait = int(exc.headers.get("Retry-After") or 30 * (attempt + 1))
                        print(f"      QLever 429; waiting {wait} s")
                        time.sleep(wait)
                    except Exception as exc:  # noqa: BLE001 - fall back to the query service
                        print(f"      QLever failed ({exc}); asking the Wikidata Query Service")
                        break
                time.sleep(3)
                if done:
                    continue
            for attempt in range(8):
                try:
                    self.download(f"{WDQS}?format=json&query={q}", rel, force=force, headers=hdr)
                    break
                except urllib.error.HTTPError as exc:
                    if exc.code == 429 and attempt < 7:
                        wait = int(exc.headers.get("Retry-After") or 60) + 2
                        print(f"      429 rate limit; waiting {wait} s")
                        time.sleep(wait)
                        continue
                    if exc.code >= 500 and LEGACY_RAW:
                        print(f"      HTTP {exc.code} from the query service; asking QLever")
                        self.download(f"{QLEVER}?query={q}", rel, force=force, headers=hdr)
                        break
                    raise
                except (TimeoutError, OSError) as exc:
                    if not LEGACY_RAW:
                        raise
                    print(f"      {exc}; asking QLever")
                    self.download(f"{QLEVER}?query={q}", rel, force=force, headers=hdr)
                    break
            time.sleep(65 if LEGACY_RAW else 4)

    def process(self):
        qids = _country_qids()
        qid_iso = {q: ADM0_ALIASES.get(c, c) for c, q in qids.items()}
        out, files = {}, []
        plan = _plan(qids)
        for name in QUERIES:
            items = {}
            for qname, chunk, rel in plan:
                if qname != name:
                    continue
                if not (self.raw_dir / rel).exists():
                    print(f"    ! {rel} not fetched yet: left out")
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
                        it = items[qid] = {"qid": qid, "iso3": qid_iso.get(_qid(v.get("country"))),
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
