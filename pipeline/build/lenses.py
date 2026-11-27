"""lenses.json: per-hex colour lenses."""

from __future__ import annotations

import math
from collections import defaultdict

from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.region import COUNTRIES, ID, RICE_NOTE
from ..core.store import load_interim, write_web
from ..core.paths import WEB_DATA
import json

REQUIRES = ["_world", "_cells", "_economy", "usgs_quakes", "wikidata", "states.json"]
PRODUCES = ["lenses.json"]

QUAKE_RADIUS_KM = 100
GROUPS = [{"id": "people", "name": "사람"}, {"id": "prosperity", "name": "경제"}, {"id": "knowledge", "name": "지식·문화"},
          {"id": "hazards", "name": "재해"}, {"id": "land", "name": "땅"}]


def pctl(vals, q):
    v = sorted(x for x in vals if x is not None)
    if not v:
        return 0
    return v[min(len(v) - 1, max(0, int(q * (len(v) - 1))))]


def lens(id, group, name, emoji, unit, fmt, scale, ramp, higher, source, desc, values, domain=None, note=None, icon=None, **extra):
    if domain is None:
        lo, hi = pctl(values, 0.02), pctl(values, 0.98)
        if scale == "log":
            lo = max(lo, 1e-6)
        if hi <= lo:
            hi = lo + 1
        domain = [lo, hi]
    out = {"id": id, "group": group, "name": name, "icon": icon or f"l-{id}", "emoji": emoji, "unit": unit, "format": fmt, "scale": scale,
           "domain": domain, "ramp": ramp, "higher_is": higher, "source": source, "description": desc, "values": values, **extra}
    if note:
        out["note"] = note
    return out


def build() -> None:
    w = load_interim("_world")
    cells = load_interim("_cells")
    econ = load_interim("_economy")
    q = load_interim("usgs_quakes")
    wd = load_interim("wikidata")
    states = json.loads((WEB_DATA / "states.json").read_text())
    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    owner = w["owner"]
    n = grid.size
    ours = [o >= 0 for o in owner]
    pop, pop15, gdp, land = cells["pop"], cells["pop2015"], cells["gdp"], cells["land_km2"]

    def per(fn):
        return [fn(i) if ours[i] else None for i in range(n)]

    density = per(lambda i: round(pop[i] / land[i], 1) if land[i] >= 50 else None)
    growth = per(lambda i: round(pop[i] / pop15[i] - 1, 4) if pop15[i] >= 2000 else None)
    gdp_pc = per(lambda i: round(gdp[i] / pop[i]) if pop[i] >= 2000 and gdp[i] > 0 else None)
    gdp_density = per(lambda i: round(gdp[i] / land[i]) if land[i] >= 50 and gdp[i] > 0 else None)
    shares = econ["shares"]
    agri = per(lambda i: round(shares[owner[i]][0], 4) if shares[owner[i]] else None)
    ind = per(lambda i: round(shares[owner[i]][1], 4) if shares[owner[i]] else None)
    per_million = lambda key: [round(s["yields"][key] / s["population"] * 1e6, 1) if s.get("yields") and s.get("population", 0) > 1e5 else None for s in states]
    uni_pm, mus_pm = per_million("science"), per_million("culture")
    unis = per(lambda i: uni_pm[owner[i]])
    muses = per(lambda i: mus_pm[owner[i]])
    elev = per(lambda i: max(0, w["elev"][i]))
    pct = w["pct"]
    forest = per(lambda i: round(pct["forest"][i] / 100, 2))
    farm = per(lambda i: round((pct["crop"][i] + pct["pasture"][i]) / 100, 2))
    paddy = per(lambda i: round(w["extra_pct"]["irrigated"][i] / 100, 2))
    developed = per(lambda i: round(w["extra_pct"]["urban"][i] / 100, 3))
    iso_idx = {c["iso3"]: k for k, c in enumerate(COUNTRIES)}
    country = per(lambda i: iso_idx[w["provinces"][owner[i]]["iso3"]])

    # Earthquakes within 100 km of the hex centre, by a coarse spatial bucket.
    buckets = defaultdict(list)
    for e in q["quakes"]:
        x, y = proj(e["lon"], e["lat"])
        buckets[(int(x // QUAKE_RADIUS_KM), int(y // QUAKE_RADIUS_KM))].append((x, y, e["mag"]))
    quakes, maxmag = [None] * n, [None] * n
    for i in range(n):
        if not ours[i]:
            continue
        cx, cy = grid.center(*grid.col_row(i))
        bx, by = int(cx // QUAKE_RADIUS_KM), int(cy // QUAKE_RADIUS_KM)
        cnt, mm = 0, None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for x, y, m in buckets.get((bx + dx, by + dy), ()):
                    if (x - cx) ** 2 + (y - cy) ** 2 <= QUAKE_RADIUS_KM ** 2:
                        cnt += 1
                        mm = m if mm is None or m > mm else mm
        quakes[i] = cnt
        maxmag[i] = mm
    yrs = q["years"]

    L = [
        lens("density", "people", "인구 밀도", "👥", "명 / km²", "int", "log", ["#1b1035", "#4b2377", "#9a3b8a", "#e0645e", "#f9b24a", "#fff3a8"],
             "neutral", "ghsl_pop", "육각형의 2025년 거주 인구(GHS-POP)를 그 육각형의 땅 넓이(물 제외)로 나눈 값.", density, icon="l-people"),
        lens("growth", "people", "인구 증감 2015→2025", "📈", "2015년 대비 변화", "pct", "linear", ["#5b1a3a", "#a8475a", "#e8a28c", "#f4efe6", "#8fc7c0", "#2f8f8a", "#0f4f5a"],
             "neutral", "ghsl_pop", "GHS-POP 2025년 추계 인구 ÷ 2015년 인구 − 1. 2025년 값은 인구조사·건물 자료로 만든 GHSL의 추계다.",
             growth, domain=[-0.2, 0.2], note="GHSL 격자 추계: 인구조사 경계와 건물 면적으로 나눈 값이라 작은 지역에서는 오차가 크다."),
        lens("gdp_pc", "prosperity", "1인당 GDP", "💵", "PPP 달러 / 명", "usd", "log", ["#3a1c0b", "#7a4413", "#b8781f", "#e3b23c", "#f6e27f", "#fffbe0"],
             "good", "kummu_gdp", "육각형의 GDP(PPP, 2024, Kummu 외) ÷ 2025년 인구. 지역 통계를 행정구역 2단계까지 나눈 추정이라 같은 시·군 안에서는 거의 같다.",
             gdp_pc, icon="l-income", note="구매력평가(PPP) 기준." + (" 북한은 나라 전체 값 하나뿐이다." if ID == "neasia" else "")),
        lens("gdp_density", "prosperity", "경제 밀도", "🏙️", "PPP 달러 / km²", "usd", "log", ["#0b0d1a", "#1f2a5a", "#3c4f9a", "#7a7fd0", "#c9b0f0", "#fff0ff"],
             "neutral", "kummu_gdp", "육각형의 GDP(PPP, 2024) ÷ 땅 넓이. 밤하늘에서 본 불빛처럼 경제 활동이 모인 곳을 보여 준다.", gdp_density),
        lens("agri_share", "prosperity", "1차 산업 비중", "🌾", "GDP 중 농림어업 비중", "pct", "linear", ["#141d05", "#2f4510", "#557019", "#84a02a", "#b8cf55", "#eef7b8"],
             "neutral", "dose", "성·도의 GDP 가운데 농림어업 비중(DOSE, 2017-2019). DOSE가 없거나 일관성 검사에 걸린 나라" + ("(한국·러시아·몽골·북한·홍콩·마카오)" if ID == "neasia" else "") + "는 세계은행 국가 비중.",
             agri, icon="l-farmland", note="한 성·도 안에서는 모두 같은 값이다."),
        lens("industry_share", "prosperity", "2차 산업 비중", "🏭", "GDP 중 광공업·건설 비중", "pct", "linear", ["#1a0f08", "#4a2410", "#8a4a1c", "#c97a2e", "#eeb05a", "#ffe3a8"],
             "neutral", "dose", "성·도의 GDP 가운데 광공업·건설 비중. 출처는 1차 산업 비중과 같다.", ind, note="한 성·도 안에서는 모두 같은 값이다."),
        lens("universities", "knowledge", "대학 (100만 명당)", "🎓", "대학 / 100만 명", "float", "log", ["#08203e", "#0f4c81", "#2a7fc1", "#5fa8e0", "#a6d1f2", "#eaf5ff"],
             "good", "wikidata", "성·도 안에 있는 위키데이터의 대학 수 ÷ 인구 × 100만.", unis, icon="l-degrees",
             note="위키데이터의 충실도가 나라마다 크게 달라, 나라 사이 비교보다는 한 나라 안의 비교에 쓰는 것이 낫다."),
        lens("museums", "knowledge", "박물관 (100만 명당)", "🏛️", "박물관 / 100만 명", "float", "log", ["#1a1033", "#3d2466", "#6b3d8f", "#a5649c", "#d99a8f", "#f7dca0"],
             "good", "wikidata", "성·도 안에 있는 위키데이터의 박물관·미술관 수 ÷ 인구 × 100만.", muses,
             note="위키데이터의 충실도가 나라마다 크게 달라" + ("(일본이 특히 촘촘하다)" if ID == "neasia" else "") + " 나라 사이 비교는 조심해야 한다."),
        lens("quakes", "hazards", "지진", "🌋", f"M5 이상 지진 수 (반경 {QUAKE_RADIUS_KM} km, {yrs[0]}-{yrs[1]})", "int", "log",
             ["#14161f", "#2e2a4a", "#5b3466", "#93405f", "#cf6a4a", "#f4b860"], "bad", "usgs_quakes",
             f"육각형 중심에서 {QUAKE_RADIUS_KM} km 안에 진앙이 있었던 규모 5.0 이상 지진의 수({yrs[0]}년-{q['as_of']}, USGS).",
             [None if v is None else max(v, 0) for v in quakes], domain=[1, max(2, pctl([v for v in quakes if v], 0.98))], icon="l-disasters",
             note="진앙 위치만 센다. 피해나 흔들림의 세기가 아니다."),
        lens("maxquake", "hazards", "가장 강한 지진", "💥", f"반경 {QUAKE_RADIUS_KM} km 안 최대 규모", "float", "linear",
             ["#14161f", "#3b2a4a", "#6b3466", "#a3405f", "#df6a4a", "#ffd070"], "bad", "usgs_quakes",
             f"육각형 중심에서 {QUAKE_RADIUS_KM} km 안에서 일어난 가장 큰 지진의 규모({yrs[0]}-{yrs[1]}, M5 이상만).", maxmag, domain=[5.0, 8.5]),
        lens("elevation", "land", "고도", "⛰️", "m", "int", "linear", ["#1f4d2b", "#5f8a3a", "#c9b26a", "#a57a4a", "#7a5a4a", "#f2f2f2"],
             "neutral", "etopo", "육각형 안 육지 표본(ETOPO1)의 평균 고도.", elev, domain=[0, 4800]),
        lens("forest", "land", "산림", "🌲", "땅 중 산림 비율", "pct", "linear", ["#0b1f0f", "#14401c", "#1f6b2b", "#3a9443", "#7fc07a", "#d5efcd"],
             "neutral", "esa_cci_lc", "육각형 땅 가운데 나무로 덮인 비율(ESA CCI 2020: 활엽·침엽·혼효림과 나무가 절반 넘는 모자이크).", forest, domain=[0, 1]),
        lens("farmland", "land", "농경지", "🚜", "땅 중 농경지 비율", "pct", "linear", ["#141d05", "#2f4510", "#557019", "#84a02a", "#b8cf55", "#eef7b8"],
             "neutral", "esa_cci_lc", "육각형 땅 가운데 농경지와 농경 모자이크의 비율(ESA CCI 2020).", farm, domain=[0, 1]),
        lens("paddy", "land", "논·관개 농지", "🍚", "땅 중 관개 농지 비율", "pct", "linear", ["#0f1a14", "#1f3a2c", "#2f6a4a", "#5fa06a", "#a8d47a", "#f0f7c0"],
             "neutral", "esa_cci_lc", "육각형 땅 가운데 관개 농지(ESA CCI 등급 20)의 비율." + (" 동아시아의 관개 농지는 대부분 논이다." if ID == "neasia" else " 논만이 아니라 밭에 물을 대는 땅도 포함한다." if not RICE_NOTE else " 이 지역의 관개 농지는 논이 많다."), paddy, domain=[0, 0.8]),
        lens("developed", "land", "시가지", "🏗️", "땅 중 인공 지표 비율", "pct", "linear", ["#121218", "#2c2c3c", "#4b4b66", "#727294", "#a3a3c2", "#e2e2f0"],
             "neutral", "esa_cci_lc", "육각형 땅 가운데 인공 지표(ESA CCI 등급 190: 건물·도로)의 비율.", developed, domain=[0, 0.4], icon="l-developed"),
        lens("country", "people", "나라", "🏳️", "나라", "category", "linear", [c["color"] for c in COUNTRIES], "neutral", "natural_earth",
             "육각형이 속한 나라(Natural Earth 기본 경계).", country, domain=[0, len(COUNTRIES) - 1],
             categories=[{"id": c["iso3"], "name": c["short"], "color": c["color"], "description": c["name"]} for c in COUNTRIES]),
    ]
    write_web("lenses.json", {"vintage": "GHSL 2025 · Kummu 2024 · ESA CCI 2020 · USGS", "groups": GROUPS, "lenses": L})
