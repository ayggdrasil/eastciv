"""counties.json: the provinces as a column table for the Explorer (this map's 'counties' are its provinces)."""

from __future__ import annotations

import json

from ..core.paths import WEB_DATA
from ..core.store import load_interim, write_web

REQUIRES = ["_world", "_cells", "states.json", "lenses.json"]
PRODUCES = ["counties.json"]


def build() -> None:
    w = load_interim("_world")
    states = json.loads((WEB_DATA / "states.json").read_text())
    lenses = {l["id"]: l for l in json.loads((WEB_DATA / "lenses.json").read_text())["lenses"]}
    owner = w["owner"]
    P = len(states)
    cells_of = [[] for _ in range(P)]
    for i, o in enumerate(owner):
        if o >= 0:
            cells_of[o].append(i)

    def mean_lens(lid, k):
        vals = [lenses[lid]["values"][i] for i in cells_of[k] if lenses[lid]["values"][i] is not None]
        return round(sum(vals) / len(vals), 3) if vals else None

    def maxv(lid, k):
        vals = [lenses[lid]["values"][i] for i in cells_of[k] if lenses[lid]["values"][i] is not None]
        return max(vals) if vals else None

    fields = [
        ("geoid", "코드", "text", "", "neutral", "natural_earth", "ISO 3166-2 코드(없으면 Natural Earth 코드)."),
        ("name", "이름", "text", "", "neutral", "natural_earth", "한국어 이름."),
        ("state", "약칭", "text", "", "neutral", "natural_earth", "지도에 쓰는 짧은 이름."),
        ("country", "나라", "text", "", "neutral", "natural_earth", "나라 코드(ISO3)."),
        ("population", "인구", "int", "명", "neutral", "ghsl_pop", "2025년 거주 인구(GHS-POP, 육각형 합)."),
        ("land_km2", "면적", "km2", "km²", "neutral", "esa_cci_lc", "육각형 땅 넓이의 합(물 제외)."),
        ("density", "인구 밀도", "float", "명/km²", "neutral", "ghsl_pop", "인구 ÷ 면적."),
        ("gdp", "GDP (PPP)", "usd", "PPP 달러", "good", "kummu_gdp", "육각형 GDP의 합(2024)."),
        ("gdp_per_capita", "1인당 GDP", "usd", "PPP 달러", "good", "kummu_gdp", "GDP ÷ 인구."),
        ("growth", "인구 증감", "pct", "2015→2025", "neutral", "ghsl_pop", "GHS-POP 2025 ÷ 2015 − 1."),
        ("agri_share", "1차 산업 비중", "pct", "", "neutral", "dose", "GDP 중 농림어업 비중."),
        ("industry_share", "2차 산업 비중", "pct", "", "neutral", "dose", "GDP 중 광공업·건설 비중."),
        ("universities", "대학", "int", "곳", "good", "wikidata", "위키데이터의 대학 수."),
        ("museums", "박물관", "int", "곳", "good", "wikidata", "위키데이터의 박물관·미술관 수."),
        ("energy_mw", "지도의 발전 설비", "int", "MW", "neutral", "wri_power", "지도에 그린 발전소(기준 이상)의 설비용량 합."),
        ("forest", "산림", "pct", "", "neutral", "esa_cci_lc", "땅 중 산림 비율."),
        ("crop", "농경지", "pct", "", "neutral", "esa_cci_lc", "땅 중 농경지 비율."),
        ("developed", "시가지", "pct", "", "neutral", "esa_cci_lc", "땅 중 인공 지표 비율."),
        ("elevation", "평균 고도", "int", "m", "neutral", "etopo", "육각형 평균 고도의 평균."),
        ("quakes", "지진 (최대 육각형)", "int", "회", "bad", "usgs_quakes", "성·도 안 육각형 가운데 가장 많은 M5+ 지진 수(반경 100 km)."),
        ("cell", "대표 육각형", "int", "", "neutral", "natural_earth", "지도에서 고리를 그릴 대표 육각형."),
    ]
    rows = []
    for k, s in enumerate(states):
        cs = cells_of[k]
        cell = None
        if cs and s.get("label"):
            from ..core.hexgrid import HexGrid
            g = HexGrid(**w["grid"])
            lx, ly = s["label"]["x"], s["label"]["y"]
            cell = min(cs, key=lambda i: (g.center(*g.col_row(i))[0] - lx) ** 2 + (g.center(*g.col_row(i))[1] - ly) ** 2)
        y = s.get("yields") or {}
        sec = s.get("sectors") or {}
        gdp = s.get("gdp")
        rows.append([s["fips"], s["name"], s["abbr"], s["country"], s.get("population"), s.get("area_km2"), s.get("density"), gdp,
                     s.get("gdp_per_capita"), s.get("growth"),
                     round(sec["agriculture"] / gdp, 4) if sec and gdp else None, round(sec["industry"] / gdp, 4) if sec and gdp else None,
                     y.get("science"), y.get("culture"), (s.get("energy") or {}).get("total"),
                     (s.get("land") or {}).get("forest"), (s.get("land") or {}).get("crop"), mean_lens("developed", k),
                     round(mean_lens("elevation", k)) if mean_lens("elevation", k) is not None else None, maxv("quakes", k), cell])
    write_web("counties.json", {
        "vintage": "GHSL 2025 · Kummu 2024 · ESA CCI 2020", "columns": [f[0] for f in fields],
        "fields": [{"key": f[0], "label": f[1], "format": f[2], "unit": f[3], "higher_is": f[4], "source": f[5], "description": f[6]} for f in fields],
        "rows": rows,
    })
