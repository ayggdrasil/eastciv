"""districts.json: each city's 'districts', chosen by published rules from what the map holds (ports, airports,
universities, museums, power plants, World Heritage sites, bases, capital status, the province's industry share)."""

from __future__ import annotations

import json
import math
from collections import defaultdict

from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.paths import WEB_DATA
from ..core.store import load_interim, write_web

REQUIRES = ["_world", "natural_earth", "wikidata", "cities.json", "nation.json", "infrastructure.json", "resources.json", "wonders.json"]
PRODUCES = ["districts.json"]

CATALOG = [
    ("government_plaza", "정부 청사 지구", "d-government_plaza", "#3a5a8a", "나라의 수도이거나 성·도의 수도(Natural Earth의 1·2급 행정 중심지)인 도시.",
     {"governmental": "행정 도시"}),
    ("campus", "학원 지구", "d-campus", "#4a7bd0", "대학이 5곳 이상이고, 인구당 대학 수가 그 나라 평균의 1.3배 이상인 도시(위키데이터).", {"scientific": "대학 도시"}),
    ("commercial_hub", "상업 중심지", "d-commercial_hub", "#c9a03a", "인구 100만 이상이고 1인당 GDP가 그 나라 평균의 1.4배 이상인 도시.", {"commercial": "상업 도시"}),
    ("industrial_zone", "산업 지구", "d-industrial_zone", "#b0602a", "성·도의 2차 산업 비중이 나라 평균의 1.1배 이상이거나, 도시 영역에 큰 화력 발전소·광산이 있는 도시.",
     {"industrial": "공업 도시"}),
    ("harbor", "항만", "d-harbor", "#2f7fb8", "도시 영역의 육각형에 Natural Earth 항구가 있는 도시.", {"maritime": "항구 도시"}),
    ("theater_square", "극장가", "d-theater_square", "#8a4ab0", "박물관·미술관이 5곳 이상이고, 인구당 수가 그 나라 평균의 1.3배 이상인 도시(위키데이터).",
     {"cultural": "문화 도시"}),
    ("entertainment_complex", "유산 관광지", "d-entertainment_complex", "#b04a6a", "도시 중심에서 도시 반경 + 15 km 안에 유네스코 세계유산이 있는 도시.",
     {"heritage": "역사 도시"}),
    ("aerodrome", "비행장", "d-aerodrome", "#3a9aa0", "도시 영역의 육각형에 주요 국제공항(Natural Earth 'major')이 있는 도시.", {"aviation": "항공 도시"}),
    ("encampment", "주둔지", "d-encampment", "#8a4a3a", "도시 중심에서 도시 반경 + 15 km 안에 위키데이터의 군사 기지가 2곳 이상 있는 도시.", {"militaristic": "군사 도시"}),
    ("aqueduct", "댐·발전소", "d-aqueduct", "#2a6a9a", "도시 영역에 1,000 MW 이상의 수력 발전소나 원자력 발전소가 있는 도시.", {"utility": "에너지 도시"}),
]
BADGE_ORDER = ["governmental", "industrial", "maritime", "scientific", "commercial", "cultural", "heritage", "militaristic", "utility", "aviation"]


def build() -> None:
    w = load_interim("_world")
    ne = load_interim("natural_earth")
    wd = load_interim("wikidata")
    grid, proj = HexGrid(**w["grid"]), MapProjection(**w["projection"])
    cities = json.loads((WEB_DATA / "cities.json").read_text())
    nation = json.loads((WEB_DATA / "nation.json").read_text())
    infra = json.loads((WEB_DATA / "infrastructure.json").read_text())
    res = json.loads((WEB_DATA / "resources.json").read_text())
    wonders = json.loads((WEB_DATA / "wonders.json").read_text())
    country = {c["iso3"]: c for c in nation["countries"]}
    # national per-capita references
    ref_pc = {iso: (c["gdp"] / c["population"]) if c["population"] else None for iso, c in country.items()}
    ref_uni = {iso: c["yields"]["science"] / c["population"] * 1e6 for iso, c in country.items() if c["population"]}
    ref_mus = {iso: c["yields"]["culture"] / c["population"] * 1e6 for iso, c in country.items() if c["population"]}
    ref_ind = {iso: (c["sectors"]["industry"] / c["gdp"]) if c.get("sectors") and c["gdp"] else None for iso, c in country.items()}
    capitals = [(p["lon"], p["lat"], p["featurecla"]) for p in ne["places"] if p.get("featurecla") and "capital" in p["featurecla"].lower()]

    def pts(items):
        out = []
        for it in items:
            x, y = proj(it["lon"], it["lat"])
            out.append((x, y, it))
        return out

    bases = pts([it for it in wd.get("military", []) if it.get("ko") or it.get("en")])
    ports_by_cell = defaultdict(list)
    for p in infra["ports"]:
        ports_by_cell[p["cell"]].append(p)
    air_by_cell = defaultdict(list)
    for a in infra["airports"]:
        if a["hub"] == "L":
            air_by_cell[a["cell"]].append(a)
    plants_by_cell = defaultdict(list)
    for it in res["items"]:
        plants_by_cell[it["cell"]].append(it)

    out = {}
    for c in cities:
        iso = c["country"]
        fp = set(c["footprint"]) | {c["cell"]}
        r_km = math.sqrt(max(c.get("area_km2") or 1, 1) / math.pi)
        reach = r_km + 15
        ds = []
        pop = c["population"]
        # capital
        cap = c.get("capital")
        prov_cap = any(abs(lon - c["lon"]) < 0.4 and abs(lat - c["lat"]) < 0.35 for lon, lat, f in capitals)
        if cap or prov_cap:
            ds.append({"id": "government_plaza", "lq": None, "emp": None, "score": 9 if cap else 1.2, "via": "rule",
                       "note": "나라의 수도" if cap else "성·도의 행정 중심지"})
        uni = c["yields"].get("science") or 0
        if uni >= 5 and ref_uni.get(iso):
            lq = (uni / pop * 1e6) / ref_uni[iso]
            if lq >= 1.3:
                ds.append({"id": "campus", "lq": round(lq, 2), "emp": uni, "score": lq, "via": "rule", "note": f"대학 {uni}곳"})
        mus = c["yields"].get("culture") or 0
        if mus >= 5 and ref_mus.get(iso):
            lq = (mus / pop * 1e6) / ref_mus[iso]
            if lq >= 1.3:
                ds.append({"id": "theater_square", "lq": round(lq, 2), "emp": mus, "score": lq, "via": "rule", "note": f"박물관·미술관 {mus}곳"})
        if pop >= 1_000_000 and c.get("gdp_per_capita") and ref_pc.get(iso):
            lq = c["gdp_per_capita"] / ref_pc[iso]
            if lq >= 1.4:
                ds.append({"id": "commercial_hub", "lq": round(lq, 2), "emp": None, "score": lq, "via": "rule",
                           "note": f"1인당 GDP가 나라 평균의 {lq:.1f}배"})
        big = [it for j in fp for it in plants_by_cell[j] if (it["type"] in ("coal_plant", "gas_plant", "oil_plant") and (it["value"] or 0) >= 3000)
               or it["type"] in ("coal_mine", "iron", "copper", "gold", "nickel", "oil", "gas")]
        sec = c.get("sectors")
        ind_lq = (sec["industry"] / c["gdp"]) / ref_ind[iso] if sec and c.get("gdp") and ref_ind.get(iso) else None
        if (ind_lq and ind_lq >= 1.1) or big:
            ds.append({"id": "industrial_zone", "lq": round(ind_lq, 2) if ind_lq else None, "emp": None,
                       "score": (ind_lq or 1.0) + 0.3 * min(len(big), 3), "via": "rule",
                       "note": ("성·도의 2차 산업 비중이 나라의 " + f"{ind_lq:.2f}배" if ind_lq and ind_lq >= 1.1 else "") +
                               (f"{' · ' if ind_lq and ind_lq >= 1.1 else ''}{big[0]['name']}" if big else "")})
        prt = [p for j in fp for p in ports_by_cell[j]]
        if prt:
            ds.append({"id": "harbor", "lq": None, "emp": len(prt), "score": 1.6 + 0.2 * len(prt), "via": "rule",
                       "note": ", ".join(p["name"] for p in prt[:3])})
        apt = [a for j in fp for a in air_by_cell[j]]
        if apt:
            ds.append({"id": "aerodrome", "lq": None, "emp": len(apt), "score": 1.1, "via": "rule", "note": ", ".join(a["name"] for a in apt[:2])})
        whs = [x for x in wonders["wonders"] if math.hypot(x["x"] - c["x"], x["y"] - c["y"]) <= reach]
        if whs:
            ds.append({"id": "entertainment_complex", "lq": None, "emp": len(whs), "score": 1.3 + 0.15 * len(whs), "via": "rule",
                       "note": ", ".join(x["name"] for x in whs[:3])})
        nb = [it for x, y, it in bases if math.hypot(x - c["x"], y - c["y"]) <= reach]
        if len(nb) >= 2:
            ds.append({"id": "encampment", "lq": None, "emp": len(nb), "score": 1.0 + 0.1 * len(nb), "via": "rule",
                       "note": ", ".join(n for n in ((it.get("ko") or it.get("en")) for it in nb) if n)[:80]})
        hyd = [it for j in fp for it in plants_by_cell[j] if it["type"] == "nuclear" or (it["type"] == "hydro" and (it["value"] or 0) >= 1000)]
        if hyd:
            ds.append({"id": "aqueduct", "lq": None, "emp": None, "score": 1.2, "via": "rule", "note": ", ".join(it["name"] for it in hyd[:2])})
        ds.sort(key=lambda d: -d["score"])
        ds = ds[:5]
        badge = None
        if ds:
            cat = {cid: (name, badges) for cid, name, _, _, _, badges in CATALOG}
            top = ds[0]
            name, badges = cat[top["id"]]
            label = "수도" if top["id"] == "government_plaza" and c.get("capital") else list(badges.values())[0]
            badge = {"id": list(badges)[0], "label": label, "district": top["id"], "basis": "rule", "text": f"{name}: {top['note']}"}
        out[c["id"]] = {"emp": None, "avg_pay": None, "counties": None, "top": [],
                        "districts": [{k: v for k, v in d.items() if k != "score"} for d in ds], "badge": badge}
    n = sum(1 for v in out.values() if v["districts"])
    print(f"    {n} of {len(out)} cities have at least one district")
    write_web("districts.json", {
        "version": 1, "vintage": "지도 자료로 정한 규칙 (Natural Earth, 위키데이터, WRI, Kummu, DOSE)", "year": 2025,
        "sources": ["natural_earth", "natural_earth_roads", "wikidata", "wri_power", "kummu_gdp", "dose"],
        "rule": {"text": "도시마다 아래 규칙을 통과한 지구를 점수 순으로 최대 5개 보인다. 고용 통계(미국판의 BLS QCEW)가 이 지역에는 없으므로, "
                         "지도에 실린 시설과 지표로 정한다: " + " ".join(f"{name}: {desc}" for _, name, _, _, desc, _ in CATALOG) +
                         " 도시 유형 배지는 점수가 가장 높은 지구에서 온다(수도는 언제나 '수도')."},
        "catalog": [{"id": cid, "name": name, "icon": ic, "color": col, "naics": [], "own": [], "sub": {}, "badge": {"id": list(b)[0], "label": list(b.values())[0]},
                     "description": desc, "caveat": None} for cid, name, ic, col, desc, b in CATALOG],
        "industries": {}, "national": {}, "cities": out, "counties": {},
    })
