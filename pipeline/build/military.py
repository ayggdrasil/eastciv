"""military.json: military bases from Wikidata as forts, plus national personnel and spending (World Bank)."""

from __future__ import annotations

import json
import math
import re

from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.paths import WEB_DATA
from ..core.region import COUNTRIES, ID
from ..core.store import load_interim, write_web

REQUIRES = ["_world", "wikidata", "worldbank", "cities.json", "states.json"]
PRODUCES = ["military.json"]

COMPONENTS = [{"id": "army", "name": "육군·지상군", "codes": []}, {"id": "navy", "name": "해군", "codes": []},
              {"id": "air_force", "name": "공군", "codes": []}, {"id": "marines", "name": "해병대", "codes": []},
              {"id": "other", "name": "기타·미분류", "codes": []}]


def component_of(it):
    t = " ".join((it.get("types") or []) + [it.get("en") or ""]).lower()
    if re.search(r"naval|navy|fleet|submarine|port", t):
        return "navy"
    if re.search(r"air ?base|airbase|air force|airfield|air station|aerodrome", t):
        return "air_force"
    if re.search(r"marine", t):
        return "marines"
    if re.search(r"army|garrison|camp|barracks|fort|military base|brigade|division", t):
        return "army"
    return "other"


def build() -> None:
    w = load_interim("_world")
    wd = load_interim("wikidata")
    wb = load_interim("worldbank")["latest"]
    grid, proj, owner = HexGrid(**w["grid"]), MapProjection(**w["projection"]), w["owner"]
    states = json.loads((WEB_DATA / "states.json").read_text())
    cities = json.loads((WEB_DATA / "cities.json").read_text())
    city_of = {}
    for c in cities:
        city_of.setdefault(c["cell"], c["id"])
        for j in c["footprint"]:
            city_of.setdefault(j, c["id"])

    def land_cell(x, y):
        c = grid.cell_at(x, y)
        if c < 0:
            return -1
        if owner[c] >= 0:
            return c
        nb = [j for j in grid.neighbours(c) if owner[j] >= 0]
        return min(nb, key=lambda j: math.dist(grid.center(*grid.col_row(j)), (x, y))) if nb else -1

    inst = []
    for it in wd.get("military", []):
        if not (it.get("ko") or it.get("en")):
            continue  # an unlabelled item is no use on the map or in lists
        if ID != "neasia" and set(it.get("types") or []) <= {"barracks"} and not it.get("operators"):
            continue  # Europe's Wikidata lists ~2,000 barracks (many long closed German Kasernen): bases only
        x, y = proj(it["lon"], it["lat"])
        cell = land_cell(x, y)
        if cell < 0:
            continue
        st = states[owner[cell]]
        ops = it.get("operators") or []
        foreign = None
        if any("United States" in o or "U.S." in o for o in ops) and st["country"] != "USA":
            foreign = "미군"
        elif any("Russia" in o for o in ops) and st["country"] != "RUS":
            foreign = "러시아군"
        elif any(o.startswith("British") or "Royal Air Force" in o or "Royal Navy" in o or "British Army" in o for o in ops) and st["country"] != "GBR":
            foreign = "영국군"
        elif any("French" in o for o in ops) and st["country"] != "FRA":
            foreign = "프랑스군"
        elif any("NATO" in o for o in ops):
            foreign = "NATO"
        inst.append({"id": it["qid"], "name": it.get("ko") or it.get("en") or it["qid"], "name_en": it.get("en"),
                     "component": component_of(it), "joint": False, "status": "act", "tier": "base", "curated": False,
                     "area_km2": None, "cells": None, "x": round(x, 1), "y": round(y, 1), "cell": cell, "county": st["fips"],
                     "cbsa": city_of.get(cell), "state": st["abbr"], "state_filed": st["abbr"], "country": st["country"],
                     "operator": ", ".join(ops[:2]) or None, "foreign": foreign})
    v = lambda iso, code: (wb.get(iso, {}).get(code) or {}).get("value")
    yr = lambda iso, code: (wb.get(iso, {}).get(code) or {}).get("year")
    national = {}
    for c in COUNTRIES:
        iso = c["iso3"]
        national[iso] = {"personnel": v(iso, "MS.MIL.TOTL.P1"), "personnel_year": yr(iso, "MS.MIL.TOTL.P1"),
                         "spending_usd": v(iso, "MS.MIL.XPND.CD"), "spending_year": yr(iso, "MS.MIL.XPND.CD"),
                         "pct_gdp": (v(iso, "MS.MIL.XPND.GD.ZS") or 0) / 100 if v(iso, "MS.MIL.XPND.GD.ZS") is not None else None,
                         "bases_mapped": sum(1 for i in inst if i["country"] == iso)}
    cities_out = {}
    for c in cities:
        r = math.sqrt(max(c.get("area_km2") or 1, 1) / math.pi) + 15
        near = [i for i in inst if math.hypot(i["x"] - c["x"], i["y"] - c["y"]) <= r]
        if len(near) >= 2:
            naval = sum(1 for i in near if i["component"] == "navy") > len(near) / 2
            cities_out[c["id"]] = {"tier": "fortress" if len(near) >= 5 else "garrison", "armed_forces": None, "share": None, "naval": naval,
                                   "installations": [i["id"] for i in near[:8]], "installation_count": len(near)}
    print(f"    {len(inst)} bases ({sum(1 for i in inst if i['foreign'])} foreign-operated); {len(cities_out)} cities with an encampment")
    write_web("military.json", {
        "version": 1, "vintage": {"installations": f"Wikidata, queried {wd.get('as_of')}", "personnel": "World Bank WDI", "spending": "World Bank WDI (SIPRI)"},
        "sources": ["wikidata", "worldbank"],
        "rule": "도시 중심에서 도시 반경 + 15 km 안에 위키데이터의 군사 기지가 2곳 이상이면 주둔지, 5곳 이상이면 요새.",
        "rules": {"installations": "위키데이터에서 '군사 기지(Q245016)'나 그 바로 아래 분류, 또는 '해군 기지(Q1324633)'인 항목 가운데 좌표가 있고 폐쇄되지 않은 곳. "
                                   "병력·면적 자료가 없어 모두 같은 크기로 그린다. 공개된 위키데이터 항목일 뿐 완전한 목록이 아니다.",
                  "tier": "모든 기지를 '기지'로 표시한다(크기 자료 없음).", "encampment": "위 rule 참조."},
        "flagships": [], "caveats": "위키데이터에 실린 곳만이며 나라마다 충실도가 다르다. 병력 수는 나라 전체(세계은행)뿐이다.",
        "components": COMPONENTS, "installations": inst, "ranges": [], "states": {}, "national": national, "cities": cities_out,
    })
