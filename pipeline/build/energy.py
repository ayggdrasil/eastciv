"""Helpers (not a builder): which power plants and plant clusters the map shows, shared by resources.py (the map's
icons) and economy.py (energy by province), so both count exactly the same sites."""

from __future__ import annotations

from collections import defaultdict

# WRI primary_fuel → map type, with the rule that selects sites. "site" types show one plant ≥ min_mw; "hex" types
# sum all plants of the fuel inside a hex and show the hex when the total reaches min_mw.
PLANT_TYPES = [
    {"id": "nuclear", "fuel": ["Nuclear"], "mode": "site", "min_mw": 0, "name": "원자력 발전소", "emoji": "☢️", "color": "#e8d44d",
     "rule": "원자로가 있는 모든 원자력 발전소."},
    {"id": "hydro", "fuel": ["Hydro"], "mode": "site", "min_mw": 1000, "name": "수력 발전소", "emoji": "💧", "color": "#3fa7d6",
     "rule": "설비용량 1,000 MW 이상의 수력 발전소(양수 포함)."},
    {"id": "coal_plant", "fuel": ["Coal", "Petcoke"], "mode": "site", "min_mw": 3000, "name": "석탄 화력", "emoji": "🏭", "color": "#5a5a5a",
     "rule": "설비용량 3,000 MW 이상의 석탄 화력 발전소. (중국에는 1,000 MW 넘는 석탄 발전소가 수백 곳 있어 기준을 높였다.)"},
    {"id": "gas_plant", "fuel": ["Gas"], "mode": "site", "min_mw": 1500, "name": "가스 화력", "emoji": "⚡", "color": "#f08a24",
     "rule": "설비용량 1,500 MW 이상의 가스 화력 발전소."},
    {"id": "oil_plant", "fuel": ["Oil"], "mode": "site", "min_mw": 1000, "name": "석유 화력", "emoji": "🛢️", "color": "#6b4f3a",
     "rule": "설비용량 1,000 MW 이상의 석유 화력 발전소."},
    {"id": "geothermal", "fuel": ["Geothermal"], "mode": "hex", "min_mw": 50, "name": "지열 발전", "emoji": "♨️", "color": "#d9534f",
     "rule": "한 육각형 안의 지열 발전 설비가 합쳐서 50 MW 이상인 곳."},
    {"id": "wind", "fuel": ["Wind"], "mode": "hex", "min_mw": 400, "name": "풍력 단지", "emoji": "🌬️", "color": "#9fd8cb",
     "rule": "한 육각형 안의 풍력 설비가 합쳐서 400 MW 이상인 곳."},
    {"id": "solar", "fuel": ["Solar"], "mode": "hex", "min_mw": 300, "name": "태양광 단지", "emoji": "☀️", "color": "#ffc93c",
     "rule": "한 육각형 안의 태양광 설비가 합쳐서 300 MW 이상인 곳."},
]
# Regions with fewer big plants than China lower the coal and gas thresholds (core/regions/*.py ENERGY_MIN).
from ..core.region import ENERGY_MIN  # noqa: E402

for _t in PLANT_TYPES:
    if _t["id"] in ENERGY_MIN and ENERGY_MIN[_t["id"]] != _t["min_mw"]:
        _t["min_mw"] = ENERGY_MIN[_t["id"]]
        _t["rule"] = f"설비용량 {_t['min_mw']:,} MW 이상의 {_t['name']} 발전소."
BY_FUEL = {f: t for t in PLANT_TYPES for f in t["fuel"]}
WRI_NOTE = ("WRI 세계 발전소 데이터베이스 v1.3(2021)에 실린 발전소만 센다. 2021년 이후 지어진 발전소(특히 최근의 태양광·풍력)는 "
            "빠져 있고, 기준 미만의 발전소는 지도에 없다. 그러므로 이 합계는 그 지역의 전체 발전 설비용량이 아니다.")


def select_plants(plants, cell_of):
    """Map sites from WRI plants. cell_of(lon, lat) → land cell or -1. Returns a list of site dicts:
    {type, name, lon, lat, cell, mw, n, iso3, detail}."""
    out = []
    hex_sum = defaultdict(lambda: {"mw": 0.0, "n": 0, "names": [], "lon": 0.0, "lat": 0.0, "iso3": None})
    for p in plants:
        t = BY_FUEL.get(p["fuel"])
        if not t:
            continue
        cell = cell_of(p["lon"], p["lat"])
        if cell < 0:
            continue
        if t["mode"] == "site":
            if p["mw"] >= t["min_mw"] and p["mw"] > 0:
                yr = f", {int(p['year'])}년 가동" if p.get("year") else ""
                out.append({"type": t["id"], "name": p["name"], "lon": p["lon"], "lat": p["lat"], "cell": cell, "mw": round(p["mw"]),
                            "n": 1, "iso3": p["iso3"], "detail": f"{p['owner'] or '운영사 미상'}{yr}"})
        else:
            h = hex_sum[(t["id"], cell)]
            h["mw"] += p["mw"]
            h["n"] += 1
            h["iso3"] = h["iso3"] or p["iso3"]
            h["lon"] += p["lon"] * p["mw"]
            h["lat"] += p["lat"] * p["mw"]
            h["names"].append((p["mw"], p["name"]))
    for (tid, cell), h in hex_sum.items():
        t = next(x for x in PLANT_TYPES if x["id"] == tid)
        if h["mw"] < t["min_mw"] or h["mw"] <= 0:
            continue
        names = [n for _, n in sorted(h["names"], reverse=True)]
        out.append({"type": tid, "name": names[0] if h["n"] == 1 else f"{names[0]} 외 {h['n'] - 1}곳", "lon": h["lon"] / h["mw"],
                    "lat": h["lat"] / h["mw"], "cell": cell, "mw": round(h["mw"]), "n": h["n"], "iso3": h["iso3"],
                    "detail": f"발전소 {h['n']}곳 합계"})
    return out
