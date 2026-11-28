"""Cities, provinces and countries with their yields: cities.json, states.json, nation.json.

Gold is GDP at purchasing power parity (Kummu et al., 2024), summed over hexes for provinces and countries. A city's
GDP is its UN population × the GDP per person of its own area on the 5′ GDP grid (the disc of the city's UN area
around its population-weighted centre). Food and Production split Gold by the province's agriculture and industry
shares (DOSE; World Bank national shares where DOSE is missing or fails a consistency test). Science and Culture count
Wikidata's universities and museums.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter, defaultdict

import numpy as np

from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.region import ADM0_ALIASES, BY_ISO3, CITY_MIN_POP, CITY_NOTE, COUNTRIES, EN, EXTRA_ECONOMIES, GROUP, ID, ISO3, NAME, WIKIDATA_NOTE
from ..core.store import load_interim, save_interim, write_web
from .energy import PLANT_TYPES, WRI_NOTE, select_plants
from .ko_cities import KO_CITY_TABLE

REQUIRES = ["_world", "_cells", "wup_cities", "dose", "worldbank", "wikidata", "natural_earth", "wri_power"]
PRODUCES = ["cities.json", "states.json", "nation.json", "_economy"]

MIN_CITY_POP = CITY_MIN_POP  # 200,000; the world map 500,000
MIN_PROVINCE_TOP_POP = 50_000
YEAR = 2025
GROWTH_YEARS = [2020, 2025]
PROVINCE_GROWTH_YEARS = [2015, 2025]

YIELDS = [
    {"key": "food", "icon": "y-food", "emoji": "🌾", "label": "식량", "color": "#7fbf3f", "unit": "usd",
     "description": "농림어업 부가가치(PPP 달러, 추정): 금(GDP)에 그 성·도의 1차 산업 비중을 곱한 값. 비중은 DOSE(2017-2019년 지역 통계), "
     "없거나 일관성 검사에 걸리면 세계은행 국가 비중."},
    {"key": "production", "icon": "y-production", "emoji": "⚙️", "label": "생산", "color": "#d9823b", "unit": "usd",
     "description": "광공업·건설(2차 산업) 부가가치(PPP 달러, 추정): 금(GDP)에 그 성·도의 2차 산업 비중을 곱한 값. 출처는 식량과 같다."},
    {"key": "gold", "icon": "y-gold", "emoji": "💰", "label": "금", "color": "#f2c94c", "unit": "usd",
     "description": "국내총생산(GDP), 구매력평가(PPP) 국제달러, 2024년. Kummu 외(2025)가 지역 통계를 행정구역 2단계까지 나눠 인구 격자에 곱한 "
     "격자 GDP를 육각형·성·나라마다 더했다. 도시는 UN 인구 × 그 도시 면적 안의 1인당 GDP."},
    {"key": "science", "icon": "y-science", "emoji": "🔬", "label": "과학", "color": "#4fa3e0", "unit": "count",
     "description": f"위키데이터에 좌표와 함께 실린 대학(Q3918과 하위 분류) 수. 위키데이터는 나라마다 충실도가 달라({WIKIDATA_NOTE}) "
     "실제 대학 수보다 위키데이터 편집의 밀도를 함께 반영한다."},
    {"key": "culture", "icon": "y-culture", "emoji": "🎭", "label": "문화", "color": "#b07ce0", "unit": "count",
     "description": "위키데이터에 좌표와 함께 실린 박물관·미술관(Q33506과 하위 분류) 수. 과학과 같은 주의가 필요하다" + ("(일본 박물관이 특히 촘촘히 실려 있다)." if ID == "neasia" else ".")},
]
SECTORS = {"agriculture": "농림어업 (1차)", "industry": "광공업·건설 (2차)", "services": "서비스업 (3차)"}

# DOSE region names that differ from Natural Earth's (after normalisation).
DOSE_ALIAS = {
    ("RUS", "adygey"): "adygea", ("RUS", "altay"): "altai krai", ("RUS", "arkhangelsk"): "arhangelsk", ("RUS", "buryat"): "buryatia",
    ("RUS", "chechnya"): "chechen", ("RUS", "chita"): "transbaikal", ("RUS", "chukchi"): "chukotka",
    ("RUS", "st petersburg"): "saint petersburg", ("RUS", "ingush"): "ingushetia", ("RUS", "kabardin-balkar"): "kabardino-balkar",
    ("RUS", "kalmyk"): "kalmykia", ("RUS", "khakass"): "khakassia", ("RUS", "maga buryatdan"): "magadan", ("RUS", "mariy-el"): "mari el",
    ("RUS", "moskovskaya"): "moscow region", ("RUS", "moskva"): "moscow city", ("RUS", "nizhegorod"): "nizhny novgorod",
    ("RUS", "north ossetia"): "north ossetia-alania", ("RUS", "orel"): "oryol", ("RUS", "perm"): "perm krai",
    ("RUS", "primorye"): "primorsky", ("RUS", "sakha yakutia"): "sakha", ("RUS", "stavropol"): "stavropol", ("RUS", "tuva"): "tyva",
    ("RUS", "yevrey"): "jewish autonomous region", ("RUS", "khanty-mansiy"): "tyumen", ("RUS", "yamal-nenets"): "tyumen",
    ("RUS", "nenets"): "arhangelsk", ("RUS", "gorno-altay"): "altai krai",
    ("MNG", "bayanhongor"): "bayankhongor", ("MNG", "darhan-uul"): "darkhan-uul", ("MNG", "dzavhan"): "zavkhan",
    ("MNG", "govi-altay"): "govi-altai", ("MNG", "govi-sumber"): "govisumber", ("MNG", "hentiy"): "khentii", ("MNG", "hovd"): "khovd",
    ("MNG", "hovsgol"): "khuvsgul", ("MNG", "orhon"): "orkhon", ("MNG", "suhbaatar"): "sukhbaatar", ("MNG", "tov"): "tuv",
    ("CHN", "inner mongol"): "inner mongolia", ("CHN", "xizang"): "tibet",
}
# max gap between DOSE's GDP-weighted national shares and the World Bank's (2017-19 regional data vs a recent national
# year): the first map's 3 points for farming caught DOSE's broken Korean rows; later maps allow 5 (India's farm share fell
# from 20% to 16% in five years).
SANITY_IND, SANITY_AG = (0.05, 0.03) if ID == "neasia" else (0.05, 0.05)

# Korean names for small cities that neither Natural Earth nor Wikidata labels in Korean (Chinese per the
# Korean standard romanisation of Chinese, Russian as usual in Korean).
KO_CITY_FIX = {
    "Longgang": "룽강", "Shengze": "성쩌", "Huidong": "후이둥", "Jiashan": "자산", "Xianyou": "셴유", "Lili": "리리", "Haifeng": "하이펑",
    "Hui'an": "후이안", "Raoping": "라오핑", "Cangnan": "창난", "Changxing": "창싱", "Huilai": "후이라이", "Linqu": "린취",
    "Yangkou": "양커우", "Jianhu": "젠후", "Shehong": "서훙", "Suining": "쑤이닝", "Anyi": "안이", "Binhai": "빈하이", "Yishui": "이수이",
    "Changyuan": "창위안", "Boluo": "보뤄", "Fengshun": "펑순", "Yudu": "위두", "Caoxian": "차오셴", "Xilu": "시루", "Pujiang": "푸장",
    "Siyang": "쓰양", "Jieshi": "제스", "Funing": "푸닝", "Xiangyin": "샹인", "Tanghe": "탕허", "Anji": "안지", "Kultaevo": "쿨타예보",
    "Jakdo-dong": "작도동", "Tuen Mun": "툰먼", "Chengtougu": "청터우구", "Jinhe": "진허", "Rajon Swerdlowski": "스베르들롭스키",
    "Guxian": "구셴", "Zhaishang": "자이상", "Shengshan": "성산", "Yanshi District": "옌스",
}  # max gap between DOSE's GDP-weighted national mean and the World Bank's share


# UN WUP city names that are plainly wrong (a city in Odisha labelled "Cape Town").
WUP_NAME_FIX = {("IND", "Cape Town"): "Cuttack", ("FIN", "Helsingfors"): "Helsinki", ("DEU", "Halle (Saale)"): "Halle",
                ("ESP", "Oviedo / Uviéu"): "Oviedo"}

# Korean names fixed by country (current Korean usage where Natural Earth or Wikidata keep an older form).
KO_CITY_FIX_BY_ISO = {
    "UKR": {"Kyiv": "키이우", "Kiev": "키이우", "Kyiv (Kiev)": "키이우", "Odesa": "오데사", "Odessa": "오데사", "Dnipro": "드니프로",
            "Lviv": "리비우", "Kharkiv": "하르키우", "Zaporizhzhia": "자포리자", "Mykolaiv": "미콜라이우"},
    "BLR": {"Minsk": "민스크"},
    "MMR": {"Yangon": "양곤", "Yangon (Rangoon)": "양곤", "Mandalay": "만달레이", "Nay Pyi Taw": "네피도", "Naypyidaw": "네피도"},
    "IND": {"Bengaluru": "벵갈루루", "Bangalore": "벵갈루루", "Mumbai": "뭄바이", "Kolkata": "콜카타", "Chennai": "첸나이", "Delhi": "델리",
            "Durg": "두르그", "Thrissur": "트리슈르", "Jalgaon": "잘가온", "Rourkela": "라우르켈라", "Munger": "뭉게르", "Nellore": "넬로르",
            "Prayagraj": "프라야그라지", "Cuttack": "커틱"},
    "LKA": {"Sri Jayawardenepura Kotte": "콜롬보", "Colombo": "콜롬보"},
}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = s.replace("'", "").replace("(", " ").replace(")", " ").replace(".", " ")
    s = re.sub(r"\b(city of|autonomous okrug|autonomous region|province|-do|do|oblast|krai|republic|prefecture)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def hav_km(lon1, lat1, lon2, lat2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl, dp = math.radians(lon2 - lon1), p2 - p1
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0088 * math.asin(min(1.0, math.sqrt(a)))


def clean_en(name: str) -> str:
    m = re.match(r"^(.*?)\s*\(([^)]+)\)\s*$", name)
    if m:
        return m.group(2) if not re.search(r"[A-Za-z]", m.group(1)) or re.search(r"[^\x00-\x7f]", m.group(1)) else m.group(2)
    return name


def ko_clean(s: str, iso3: str = "CHN") -> str:
    s = re.sub(r"\s*\(.*?\)\s*", "", s).strip()
    s = re.sub(r"\s+(디스트릭트?|테실)$", "", s).strip()
    s = re.sub(r"\s+(현|구|시)$", "", s).strip()
    if iso3 == "VNM" and s[-1:] in ("성", "시") and len(s) > 2:
        return s[:-1]
    if iso3 == "THA" and s[-1:] in ("군", "주") and len(s) > 2:
        return s[:-1]
    if iso3 in ("BGD", "LKA", "MMR") and s.endswith("구") and len(s) > 2:
        return s[:-1].strip()
    if iso3 in ("TUR", "COD") and s.endswith("주") and len(s) > 2:
        return s[:-1].strip()
    if s.endswith(" 토후국"):
        return s[:-4]
    if iso3 not in ("CHN", "JPN", "KOR", "PRK"):
        return s
    for suf in ("특별자치시", "특별시", "광역시", "직할시"):
        if s.endswith(suf) and len(s) > len(suf) + 1:
            return s[: -len(suf)]
    if s in ("도쿄도",):
        return "도쿄"
    if len(s) >= 3 and s.endswith("시") and not s.endswith("도시"):
        s = s[:-1]
    return s


def rank_map(items, key, reverse=True):
    vals = [(key(it), -(it.get("population") or 0), k) for k, it in enumerate(items) if key(it) is not None]
    vals.sort(key=lambda t: ((-t[0] if reverse else t[0]), t[1]))
    out = [None] * len(items)
    for r, (_, _, k) in enumerate(vals, 1):
        out[k] = r
    return out


def build() -> None:
    w = load_interim("_world")
    cells = load_interim("_cells")
    wup = load_interim("wup_cities")
    dose = load_interim("dose")
    wb = load_interim("worldbank")
    wd = load_interim("wikidata")
    ne = load_interim("natural_earth")
    wri = load_interim("wri_power")
    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    owner, water = w["owner"], w["water"]
    provinces = w["provinces"]
    P = len(provinces)
    pop, pop15, gdp, land_km2 = cells["pop"], cells["pop2015"], cells["gdp"], cells["land_km2"]
    hexa = 1.5 * math.sqrt(3) * grid.radius ** 2

    def land_cell(lon, lat, iso3=None, reach=2):
        """The province-owned land cell at (lon, lat), else the nearest such cell within `reach` rings (same country
        when iso3 is given)."""
        x, y = proj(lon, lat)
        c = grid.cell_at(x, y)
        ok = lambda j: j >= 0 and owner[j] >= 0 and (iso3 is None or provinces[owner[j]]["iso3"] == iso3)
        if ok(c):
            return c
        best, bd = -1, 1e18
        cands = set([c]) if c >= 0 else set()
        frontier = set(cands)
        for _ in range(reach):
            nxt = set()
            for j in frontier:
                nxt.update(grid.neighbours(j))
            cands |= nxt
            frontier = nxt
        if c < 0:
            return -1
        for j in cands:
            if ok(j):
                d = math.dist(grid.center(*grid.col_row(j)), (x, y))
                if d < bd:
                    best, bd = j, d
        return best

    # --- sector shares per province -------------------------------------------------------------------
    wbl = wb["latest"]

    def wb_share(iso, code):
        v = wbl.get(iso, {}).get(code)
        return v["value"] / 100 if v else None

    nat_share = {}
    for iso in ISO3 + EXTRA_ECONOMIES:
        ag, ind = wb_share(iso, "NV.AGR.TOTL.ZS"), wb_share(iso, "NV.IND.TOTL.ZS")
        if iso == "MAC" and ag is None and ind is not None:
            ag = 0.0  # Macau reports no farming sector
        nat_share[iso] = (ag, ind) if ag is not None and ind is not None else None
    dose_by = {(r["iso3"], norm(r["region"])): r for r in dose["regions"]}
    prov_gdp = [0.0] * P
    for i, o in enumerate(owner):
        if o >= 0:
            prov_gdp[o] += gdp[i]
    matched = {}
    for k, p in enumerate(provinces):
        key = (p["iso3"], norm(p["name"]))
        key = (p["iso3"], DOSE_ALIAS.get(key, key[1]))
        if key in dose_by:
            matched[k] = dose_by[key]
    country_ok = {}
    for c in COUNTRIES:
        iso = c["iso3"]
        ks = [k for k in matched if provinces[k]["iso3"] == iso]
        tot = sum(prov_gdp[k] for k in ks)
        ns = nat_share.get(iso)
        if not ks or not tot or not ns:
            country_ok[iso] = False
            continue
        m_ind = sum(matched[k]["man"] * prov_gdp[k] for k in ks) / tot
        m_ag = sum(matched[k]["ag"] * prov_gdp[k] for k in ks) / tot
        country_ok[iso] = abs(m_ind - ns[1]) <= SANITY_IND and abs(m_ag - ns[0]) <= SANITY_AG
        print(f"    DOSE {iso}: {len(ks)} regions matched; GDP-weighted industry {m_ind:.3f} vs World Bank {ns[1]:.3f}, "
              f"agriculture {m_ag:.3f} vs {ns[0]:.3f} → {'use DOSE' if country_ok[iso] else 'use national shares'}")
    shares, share_src = [], []
    for k, p in enumerate(provinces):
        a3 = "HKG" if p["id"] == "CN-HK" else "MAC" if p["id"] == "CN-MO" else p["iso3"]
        if a3 == p["iso3"] and country_ok.get(p["iso3"]) and k in matched:
            r = matched[k]
            shares.append((r["ag"], r["man"]))
            share_src.append(f"DOSE {r['region']} {r['year']}")
        elif nat_share.get(a3):
            shares.append(nat_share[a3])
            y = wbl[a3]["NV.IND.TOTL.ZS"]["year"]
            share_src.append(f"세계은행 {BY_ISO3[a3]['short'] if a3 in BY_ISO3 else {'HKG': '홍콩', 'MAC': '마카오'}.get(a3, a3)} 국가 비중 {y}")
        else:
            shares.append(None)
            share_src.append(None)

    # --- Wikidata points → cells --------------------------------------------------------------------
    def items_cells(items):
        out = []
        for it in items:
            x, y = proj(it["lon"], it["lat"])
            c = grid.cell_at(x, y)
            if c >= 0 and owner[c] < 0:
                c = land_cell(it["lon"], it["lat"], reach=1)
            out.append((it, x, y, c))
        return out

    unis = items_cells(wd.get("universities", []))
    muse = items_cells(wd.get("museums", []))

    # --- provinces ----------------------------------------------------------------------------------
    agg = [defaultdict(float) for _ in range(P)]
    pct = w["pct"]
    for i, o in enumerate(owner):
        if o < 0:
            continue
        a = agg[o]
        a["pop"] += pop[i]
        a["pop15"] += pop15[i]
        a["gdp"] += gdp[i]
        a["land_km2"] += land_km2[i]
        a["cells"] += 1
        a["x"] += grid.center(*grid.col_row(i))[0]
        a["y"] += grid.center(*grid.col_row(i))[1]
        for key in pct:
            a["pct_" + key] += pct[key][i]
    pt = cells.get("provinces")
    if pt:  # later maps: totals by province outline (build/cells.py), not by hex owner
        for k in range(P):
            agg[k]["pop"], agg[k]["pop15"], agg[k]["gdp"] = pt["pop"][k], pt["pop2015"][k], pt["gdp"][k]
    for lst, name in ((unis, "science"), (muse, "culture")):
        for it, x, y, c in lst:
            if c >= 0 and owner[c] >= 0:
                agg[owner[c]][name] += 1
    plants = select_plants(wri["plants"], lambda lon, lat: land_cell(lon, lat, reach=2))
    energy = [defaultdict(lambda: [0, 0]) for _ in range(P)]
    for s in plants:
        o = owner[s["cell"]]
        energy[o][s["type"]][0] += s["mw"]
        energy[o][s["type"]][1] += 1

    def yields_of(g, share, sci, cul):
        food = round(g * share[0]) if share and g else None
        prod = round(g * share[1]) if share and g else None
        return {"food": food, "production": prod, "gold": round(g) if g else None, "science": int(sci), "culture": int(cul)}

    def sectors_of(g, share):
        if not share or not g:
            return None
        return {"agriculture": round(g * share[0]), "industry": round(g * share[1]), "services": round(g * (1 - share[0] - share[1]))}

    states = []
    for k, p in enumerate(provinces):
        a = agg[k]
        n = a["cells"] or 0
        g = a["gdp"]
        st = {
            "fips": p["id"], "abbr": p["short"], "name": p["ko"], "name_en": p["name_en"], "country": p["iso3"], "type": p.get("type_en"),
            "population": round(a["pop"]) if n else None, "employed": None,
            "yields": yields_of(g, shares[k], a["science"], a["culture"]) if n else None,
            "sectors": sectors_of(g, shares[k]) if n else None, "sector_source": share_src[k],
            "gdp": round(g) if n and g else None, "gdp_year": cells["year"],
            "gdp_per_capita": round(g / a["pop"]) if n and a["pop"] > 1000 else None,
            "area_km2": round(a["land_km2"]) if n else None, "density": round(a["pop"] / a["land_km2"], 1) if n and a["land_km2"] else None,
            "growth": round(a["pop"] / a["pop15"] - 1, 4) if n and a["pop15"] > 1000 else None, "growth_years": PROVINCE_GROWTH_YEARS,
            "land": {key: round(a["pct_" + key] / n / 100, 3) for key in pct} if n else None,
            "energy": {"unit": "MW", "total": sum(v[0] for v in energy[k].values()),
                       "by_type": {t["id"]: energy[k][t["id"]][0] for t in PLANT_TYPES},
                       "sites": {t["id"]: energy[k][t["id"]][1] for t in PLANT_TYPES}, "note": WRI_NOTE} if n else None,
            "label": None, "cells": n,
        }
        if n:
            cx, cy = a["x"] / n, a["y"] / n
            st["label"] = {"x": round(cx, 1), "y": round(cy, 1), "angle": 0, "size": round(max(14, min(110, math.sqrt(n * hexa) * 0.16)), 1)}
        states.append(st)
    for key in ("population", "gdp", "gdp_per_capita", "density"):
        r = rank_map(states, lambda s: s.get(key))
        for s, v in zip(states, r):
            s.setdefault("ranks", {})[key] = v
    for y in YIELDS:
        r = rank_map(states, lambda s: (s["yields"] or {}).get(y["key"]))
        for s, v in zip(states, r):
            s["ranks"][y["key"]] = v
    # abbr is unique already (regions.load_provinces)

    # --- cities -------------------------------------------------------------------------------------
    from ..core.paths import INTERIM
    rz = np.load(INTERIM / "_world_raster.npz")
    prov_r, rkm = rz["prov"], float(rz["km"])

    def prov_at(lon, lat):
        x, y = proj(lon, lat)
        c, r = int(x / rkm), int(y / rkm)
        if 0 <= r < prov_r.shape[0] and 0 <= c < prov_r.shape[1] and prov_r[r, c] > 0:
            return int(prov_r[r, c]) - 1
        return None

    cand = []
    for c in wup["cities"]:
        c = dict(c)
        c["pop25"] = c["pop"].get(str(YEAR))
        cell = land_cell(c["lon"], c["lat"], c["iso3"], reach=2)
        if cell < 0:
            continue
        k = prov_at(c["lon"], c["lat"])
        if k is not None and provinces[k]["iso3"] == c["iso3"]:
            # prefer a hex of the province the centre lies in (Seoul's one hex, not Incheon's next to it)
            if owner[cell] != k:
                ring = set([cell] + grid.neighbours(cell))
                ring |= {j for r in list(ring) for j in grid.neighbours(r)}
                near = [j for j in ring if owner[j] == k]
                if near:
                    px_, py_ = proj(c["lon"], c["lat"])
                    cell = min(near, key=lambda j: math.dist(grid.center(*grid.col_row(j)), (px_, py_)))
        else:
            k = owner[cell]
        c["prov"] = k
        c["cell0"] = cell
        cand.append(c)
    top_by_prov = {}
    for c in cand:  # sorted by population already
        top_by_prov.setdefault(c["prov"], c)
    chosen = [c for c in cand if c["pop25"] >= MIN_CITY_POP or (top_by_prov.get(c["prov"]) is c and c["pop25"] >= MIN_PROVINCE_TOP_POP)]
    print(f"    {len(chosen)} cities ({sum(c['pop25'] >= MIN_CITY_POP for c in chosen)} with ≥ {MIN_CITY_POP:,}; the rest are the largest city of a province without one)")

    # Korean names. Candidates: Natural Earth places (name_ko) and Wikidata places (≥ 40,000 people, Korean label).
    # 1) an exact English-name match within 60 km (nearest, Natural Earth first); 2) otherwise the nearest candidate
    # within 15 km whose label is a place name (not a diocese, metro area, prefecture, district office ...).
    BAD_KO = re.compile(r"(교구|도시권|수도권|광역권|경제권|대도시|지구|지역|대학|공항|역$|자치주$|현$|도$|성$|주$|구역$)")
    BAD_EN = re.compile(r"(diocese|archdiocese|metropolitan area|prefecture|region|district office|university|airport|station)", re.I)
    ko_cands = []
    for p in ne["places"]:
        if p.get("name_ko"):
            ko_cands.append((p["lon"], p["lat"], p["name_ko"], p.get("name_en") or p.get("name") or "", p.get("pop_max") or 0, 1, p.get("iso3")))
    for it in wd.get("places", []):
        if it.get("ko"):
            ko_cands.append((it["lon"], it["lat"], it["ko"], it.get("en") or "", it.get("pop") or 0, 0, it.get("iso3")))
    buckets = defaultdict(list)
    for t in ko_cands:
        buckets[(int(t[0] // 0.5), int(t[1] // 0.5))].append(t)

    def near(lon, lat, reach):
        k = int(math.ceil(reach / 40)) + 1
        for dx in range(-k, k + 1):
            for dy in range(-k, k + 1):
                for t in buckets.get((int(lon // 0.5) + dx, int(lat // 0.5) + dy), ()):
                    d = hav_km(lon, lat, t[0], t[1])
                    if d <= reach:
                        yield d, t

    SUFFIX = re.compile(r"\s+(city|shi|district|county|qu|xian|prefecture|town|municipality)$")

    def base(name):
        return SUFFIX.sub("", norm(name).replace("-shi", "").replace("-gun", "").replace("-si", "")).strip()

    def ko_name(lon, lat, en):
        """(Korean name, how): how is "fix" (a table), "exact" (an English-name match) or "near" (nearest place)."""
        iso = cur_iso[0]
        if en in KO_CITY_FIX and iso in ("CHN", "RUS", "KOR", "JPN", "PRK", "MNG"):
            return KO_CITY_FIX[en], "fix"
        if en in KO_CITY_FIX_BY_ISO.get(iso, {}):
            return KO_CITY_FIX_BY_ISO[iso][en], "fix"
        if (iso, en) in KO_CITY_TABLE:
            return KO_CITY_TABLE[(iso, en)], "fix"
        enn = base(en)
        # Later maps take names from the city's own country only (Poipet is not Aranyaprathet across the border) and a
        # nearby place only when it is about as big as the UN city (a village next to it is a different place).
        same = (lambda t: True) if ID == "neasia" else (lambda t: t[6] in (None, iso))
        exact = [(d - 20 * t[5], t) for d, t in near(lon, lat, 60) if base(t[3]) == enn and not BAD_EN.search(t[3]) and same(t)]
        if exact:
            return ko_clean(min(exact)[1][2], iso), "exact"
        reach, min_share = (15, 0) if ID == "neasia" else (10, 0.25)
        ok = [(d - 3 * t[5] - math.log10(max(t[4], 1000)), t) for d, t in near(lon, lat, reach)
              if not BAD_KO.search(t[2]) and not BAD_EN.search(t[3]) and same(t) and t[4] >= min_share * cur_pop[0]]
        return (ko_clean(min(ok)[1][2], iso), "near") if ok else (None, None)

    cur_iso = [None]
    cur_pop = [0]
    taken = {}
    cities = []
    for c in chosen:
        x, y = proj(c["lon"], c["lat"])
        cell = c["cell0"]
        if cell in taken:  # nudge to the nearest free land cell of the same country within two rings
            ring = set(grid.neighbours(cell))
            ring2 = set(j for r in ring for j in grid.neighbours(r)) | ring
            free = [j for j in ring2 if j not in taken and owner[j] >= 0 and provinces[owner[j]]["iso3"] == c["iso3"]]
            if free:
                cell = min(free, key=lambda j: math.dist(grid.center(*grid.col_row(j)), (x, y)))
        taken.setdefault(cell, c["code"])
        cur_iso[0] = c["iso3"]
        cur_pop[0] = c["pop25"] or 0
        en_parts = [clean_en(s.strip()) for s in WUP_NAME_FIX.get((c["iso3"], c["name"]), c["name"]).split(" - ")]
        en = " – ".join(en_parts)
        ko, how = ko_name(c["lon"], c["lat"], en_parts[0])
        if len(en_parts) > 1:
            ko2, _ = ko_name(c["lon"], c["lat"], en_parts[1])
            ko = f"{ko}–{ko2}" if ko and ko2 and ko2 != ko else ko
        if c["a3"] == "HKG" and c["pop25"] > 4e6:
            ko = "홍콩"
        r_km = math.sqrt(max(c.get("area_km2") or 0, 1) / math.pi)
        cities.append({"c": c, "x": x, "y": y, "cell": cell, "ko": ko or en, "en": en, "prov": c["prov"], "r": r_km, "how": how})

    # A "near" name that a bigger city already carries is that bigger city's name, not this one's (Gresik is not
    # Surabaya): later maps drop it (the English name stays until a Korean one is added to the table).
    if ID != "neasia":
        owner_of = {}
        for ct in sorted(cities, key=lambda t: -t["c"]["pop25"]):
            if ct["ko"] in owner_of and ct["how"] == "near":
                ct["ko"], ct["how"] = ct["en"], None
            owner_of.setdefault(ct["ko"], ct)
        missing = [ct for ct in cities if not re.search("[가-힣]", ct["ko"])]
        if missing:
            print(f"    {len(missing)} cities without a Korean name: " + ", ".join(f"({ct['c']['iso3']}, {ct['en']!r})" for ct in missing))

    # Same name twice: in different provinces add the province; in the same province the smaller one gets a direction.
    by_ko = defaultdict(list)
    for ct in cities:
        by_ko[ct["ko"]].append(ct)
    for name, group in by_ko.items():
        if len(group) < 2:
            continue
        provs = Counter(ct["prov"] for ct in group)
        first = {}
        for n, ct in enumerate(sorted(group, key=lambda t: -t["c"]["pop25"])):
            if provs[ct["prov"]] > 1 and ct["prov"] in first:
                big = first[ct["prov"]]
                dx, dy = ct["x"] - big["x"], ct["y"] - big["y"]
                ct["ko"] = f"{name} {'동' if dx > 0 else '서'}부" if abs(dx) > abs(dy) else f"{name} {'남' if dy > 0 else '북'}부"
            else:
                first.setdefault(ct["prov"], ct)
                # later maps leave the biggest one its plain name (Dhaka, not "다카(다카)" for a small Dhaka in Bihar)
                if len(provs) > 1 and (ID == "neasia" or n > 0):
                    countries = {provinces[t["prov"]]["iso3"] for t in group}
                    tag = provinces[ct["prov"]]["short"] if ID == "neasia" or len(countries) == 1 else BY_ISO3[provinces[ct["prov"]]["iso3"]]["short"]
                    ct["ko"] = f"{name}({tag})"

    # City GDP from the 5′ grid disc.
    z = np.load(cells["npz"])
    pop5, gdp5 = z["pop5"], z["gdp5"]
    west, north, px5 = float(z["west"]), float(z["north"]), float(z["px"])
    for ct in cities:
        c = ct["c"]
        r = max(ct["r"], 4.0)
        dlat = r / 111.0 + px5
        dlon = r / (111.0 * max(0.15, math.cos(math.radians(c["lat"])))) + px5
        lon = c["lon"]
        r0, r1 = int((north - (c["lat"] + dlat)) / px5), int((north - (c["lat"] - dlat)) / px5) + 1
        c0, c1 = int((lon - dlon - west) / px5), int((lon + dlon - west) / px5) + 1
        r0, c0 = max(r0, 0), max(c0, 0)
        sp = sg = 0.0
        for rr in range(r0, min(r1, pop5.shape[0])):
            plat = north - (rr + 0.5) * px5
            for cc in range(c0, min(c1, pop5.shape[1])):
                plon = west + (cc + 0.5) * px5
                if hav_km(lon, c["lat"], plon, plat) <= r + px5 * 55:
                    sp += float(pop5[rr, cc])
                    sg += float(gdp5[rr, cc])
        if sp > 1000 and sg > 0:
            ct["gdp_pc"] = sg / sp
        else:
            i = ct["cell"]
            ct["gdp_pc"] = gdp[i] / pop[i] if pop[i] > 100 else None
        ct["gdp"] = ct["gdp_pc"] * c["pop25"] if ct["gdp_pc"] else None

    # Footprints: land cells within the city's radius (+ a little) of its centre; a cell in one footprint only.
    claimed = {}
    for ct in sorted(cities, key=lambda t: -t["c"]["pop25"]):
        reach = ct["r"] + 0.6 * grid.radius
        fp = {ct["cell"]}
        col, row = grid.col_row(ct["cell"])
        span = int(reach / (1.5 * grid.radius)) + 2
        for rr in range(row - span, row + span + 1):
            for cc in range(col - span, col + span + 1):
                if 0 <= cc < grid.cols and 0 <= rr < grid.rows:
                    j = grid.index(cc, rr)
                    if owner[j] >= 0 and j not in claimed and math.dist(grid.center(cc, rr), (ct["x"], ct["y"])) <= reach:
                        fp.add(j)
        for j in fp:
            claimed.setdefault(j, ct["c"]["code"])
        ct["footprint"] = sorted(fp)

    # Science / culture: Wikidata items within the city's radius (+5 km) of its centre.
    def count_near(lst, ct):
        rr = max(ct["r"], 6.0) + 5.0
        return sum(1 for it, x, y, c in lst if abs(x - ct["x"]) <= rr and abs(y - ct["y"]) <= rr and math.dist((x, y), (ct["x"], ct["y"])) <= rr)

    out_cities = []
    for ct in cities:
        c = ct["c"]
        k = ct["prov"]
        prov = provinces[k]
        share = shares[k]
        g = ct["gdp"]
        series = {y: c["pop"].get(y) for y in sorted(c["pop"]) if int(y) <= YEAR}
        p0 = c["pop"].get(str(GROWTH_YEARS[0]))
        capital = c["capital"] and c["a3"] == c["iso3"]
        out_cities.append({
            "id": c["code"], "name": ct["ko"], "name_en": ct["en"],
            "full": f"{ct['ko']} 도시권 · {prov['ko']}, {BY_ISO3[c['iso3']]['short']}",
            "states": [states[k]["abbr"]], "country": c["iso3"], "metro": c["pop25"] >= MIN_CITY_POP, "capital": bool(capital),
            "x": round(ct["x"], 1), "y": round(ct["y"], 1), "lon": c["lon"], "lat": c["lat"], "cell": ct["cell"],
            "population": c["pop25"], "employed": None,
            "yields": {**yields_of(g or 0, share, count_near(unis, ct), count_near(muse, ct)), **({} if g else {"gold": None, "food": None, "production": None})},
            "sectors": sectors_of(g, share), "sector_source": share_src[k],
            "gdp": round(g) if g else None, "gdp_year": cells["year"], "gdp_per_capita": round(ct["gdp_pc"]) if ct["gdp_pc"] else None,
            "gdp_estimated": True,
            "area_km2": round(c["area_km2"], 1) if c.get("area_km2") else None, "built_km2": round(c["bu_km2"], 1) if c.get("bu_km2") else None,
            "density": round(c["pop25"] / c["area_km2"]) if c.get("area_km2") else None,
            "growth": round(c["pop25"] / p0 - 1, 4) if p0 else None, "growth_years": GROWTH_YEARS,
            "plausibility": c.get("plausibility"),
            "counties": [prov["id"]], "footprint": ct["footprint"], "pop_series": series,
        })
    for key, fn in (("population", lambda c: c["population"]), ("gdp", lambda c: c["gdp"]), ("gdp_per_capita", lambda c: c["gdp_per_capita"]),
                    ("growth", lambda c: c["growth"])):
        r = rank_map(out_cities, fn)
        for c, v in zip(out_cities, r):
            c.setdefault("ranks", {})[key] = v
    for y in YIELDS:
        r = rank_map(out_cities, lambda c: c["yields"].get(y["key"]))
        for c, v in zip(out_cities, r):
            c["ranks"][y["key"]] = v
    logp = [math.log(max(c["population"], 1)) for c in out_cities]
    for k, c in enumerate(out_cities):
        order = sorted((abs(logp[k] - logp[j]), j) for j in range(len(out_cities)) if j != k)[:5]
        c["peers"] = [out_cities[j]["id"] for _, j in order]

    # --- countries and the region -------------------------------------------------------------------
    def wbv(iso, code):
        v = wbl.get(iso, {}).get(code)
        return v["value"] if v else None

    def wby(iso, code):
        v = wbl.get(iso, {}).get(code)
        return v["year"] if v else None

    countries = []
    for c in COUNTRIES:
        iso = c["iso3"]
        ks = [k for k, p in enumerate(provinces) if p["iso3"] == iso]
        sp = sum(agg[k]["pop"] for k in ks)
        sp15 = sum(agg[k]["pop15"] for k in ks)
        g = sum(agg[k]["gdp"] for k in ks)
        y = {key: (sum((states[k]["yields"] or {}).get(key) or 0 for k in ks) if any((states[k]["yields"] or {}).get(key) is not None for k in ks) else None)
             for key in ("food", "production", "gold", "science", "culture")}
        sect = defaultdict(float)
        for k in ks:
            for key, v in (states[k]["sectors"] or {}).items():
                sect[key] += v
        wb_iso = [iso] + [e for e in EXTRA_ECONOMIES if ADM0_ALIASES.get(e) == iso]
        nominal = sum(wbv(i, "NY.GDP.MKTP.CD") or 0 for i in wb_iso) or None
        wb_pop = sum(wbv(i, "SP.POP.TOTL") or 0 for i in wb_iso) or None
        countries.append({
            **c, "states": ks, "cities": sum(1 for ct in out_cities if ct["country"] == iso),
            "population": round(sp), "population_wb": wb_pop, "population_wb_year": wby(iso, "SP.POP.TOTL"),
            "employed": None, "yields": y, "sectors": dict(sect) or None, "gdp": round(g), "gdp_year": cells["year"],
            "gdp_per_capita": round(g / sp) if sp else None,
            "gdp_nominal_usd": nominal, "gdp_nominal_year": wby(iso, "NY.GDP.MKTP.CD"),
            "area_km2": round(sum(agg[k]["land_km2"] for k in ks)), "growth": round(sp / sp15 - 1, 4) if sp15 else None,
            "growth_years": PROVINCE_GROWTH_YEARS,
            "wb": {code: wbl.get(iso, {}).get(code) for code in wb["indicators"]},
            "capital_city": next((ct["id"] for ct in out_cities if ct["country"] == iso and ct["capital"]), None),
        })
    tot = lambda key: sum(c[key] or 0 for c in countries)
    nation = {
        "name": NAME, "en": EN, "population": tot("population"), "employed": None,
        "yields": {key: sum(c["yields"][key] or 0 for c in countries) for key in ("food", "production", "gold", "science", "culture")},
        "sectors": {key: sum((c["sectors"] or {}).get(key, 0) for c in countries) for key in SECTORS},
        "gdp": tot("gdp"), "gdp_year": cells["year"], "gdp_per_capita": round(tot("gdp") / tot("population")),
        "gdp_nominal_usd": tot("gdp_nominal_usd"), "area_km2": tot("area_km2"),
        "growth": round(tot("population") / sum(sum(agg[k]["pop15"] for k in c["states"]) for c in countries) - 1, 4),
        "growth_years": PROVINCE_GROWTH_YEARS,
    }
    for c in countries:
        print(f"    {c['short']}: pop {c['population'] / 1e6:.1f} M (WB {(c['population_wb'] or 0) / 1e6:.1f} M), GDP PPP {c['gdp'] / 1e12:.2f} T, "
              f"nominal {(c['gdp_nominal_usd'] or 0) / 1e12:.2f} T, {c['cities']} cities")
    nation_out = {
        "vintage": "UN WUP 2025 · GHSL 2025 · Kummu GDP 2024", "year": YEAR,
        "gdp_vintage": f"Kummu et al. 2025, GDP PPP {cells['year']}",
        "region": {"id": ID, "name": NAME, "en": EN, "group": GROUP, "countries": [c["iso3"] for c in COUNTRIES]},
        "nation": nation, "countries": countries, "yields": YIELDS, "industries": SECTORS,
        "notes": {
            "gold": "금은 구매력평가(PPP) GDP다. 명목 GDP(세계은행, 미국 달러)는 나라 패널에 따로 적었다.",
            "cities": CITY_NOTE,
            "city_min_pop": MIN_CITY_POP,
            "city_gdp": "도시 GDP는 추정치다: UN 인구 × 도시 면적 안의 1인당 GDP(Kummu 격자). 식량·생산은 그 성·도의 산업 비중을 그대로 쓴다.",
            "sectors": ("DOSE의 한국 지역별 산업 비중은 세계은행 국가 비중과 크게 어긋나(경기도 2차 산업 1.6% 등) 쓰지 않고 국가 비중으로 대신했다."
                        if not country_ok.get("KOR") else "") if ID == "neasia" else
                       ("DOSE(지역 산업 비중)를 쓴 나라: " + (", ".join(c["short"] for c in COUNTRIES if country_ok.get(c["iso3"])) or "없음")
                        + ". 나머지 나라는 DOSE가 없거나 세계은행 국가 비중과 크게 어긋나 국가 비중을 모든 지역에 썼다."),
        },
    }
    write_web("cities.json", sorted(out_cities, key=lambda c: -c["population"]))
    write_web("states.json", states)
    write_web("nation.json", nation_out)
    save_interim("_economy", {"shares": shares, "share_src": share_src, "country_ok": country_ok,
                              "city_cells": {c["id"]: c["cell"] for c in out_cities},
                              "footprint_owner": {str(j): cid for j, cid in claimed.items()}})
