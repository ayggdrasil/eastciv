"""wonders.json: UNESCO World Heritage sites in the six countries (from Wikidata)."""

from __future__ import annotations

import json
import math
import re
from collections import defaultdict

from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.paths import WEB_DATA
from ..core.region import GROUP
from ..core.store import load_interim, write_web

REQUIRES = ["_world", "wikidata", "cities.json", "states.json"]
PRODUCES = ["wonders.json"]
NATURAL = {"(vii)", "(viii)", "(ix)", "(x)"}


def build() -> None:
    w = load_interim("_world")
    wd = load_interim("wikidata")
    grid, proj, owner = HexGrid(**w["grid"]), MapProjection(**w["projection"]), w["owner"]
    states = json.loads((WEB_DATA / "states.json").read_text())
    cities = json.loads((WEB_DATA / "cities.json").read_text())
    city_of = {}
    for c in cities:
        city_of.setdefault(c["cell"], c["id"])
        for j in c["footprint"]:
            city_of.setdefault(j, c["id"])
    sites = defaultdict(list)
    for it in wd.get("heritage", []):
        base = (it.get("whs") or "").split("-")[0].strip()
        if base:
            sites[base].append(it)

    def land_cell(x, y):
        c = grid.cell_at(x, y)
        if c >= 0 and owner[c] >= 0:
            return c
        if c < 0:
            return -1
        ring = set(grid.neighbours(c))
        ring |= {j for r in list(ring) for j in grid.neighbours(r)}
        land = [j for j in ring if owner[j] >= 0]
        return min(land, key=lambda j: math.dist(grid.center(*grid.col_row(j)), (x, y))) if land else -1

    out = []
    for base, items in sites.items():
        main = next((i for i in items if "-" not in (i.get("whs") or "")), None)
        rep = main or sorted(items, key=lambda i: i.get("whs"))[0]
        named = main or next((i for i in items if i.get("ko")), rep)
        crits = sorted({c for i in items for c in (i.get("crits") or [])})
        nat = [c for c in crits if c in NATURAL]
        kind = "natural" if nat and len(nat) == len(crits) else "mixed" if nat else "landmark"
        years = [int(i["start"][:4]) for i in items if i.get("start")]
        x, y = proj(rep["lon"], rep["lat"])
        cell = land_cell(x, y)
        if cell < 0:
            continue
        st = states[owner[cell]]
        name = named.get("ko") or named.get("en") or rep.get("en") or base
        short = re.sub(r"\s*\(.*?\)", "", name)
        out.append({"id": f"whs-{base}", "name": name, "short": short if len(short) <= 18 else short[:17] + "…",
                    "name_en": named.get("en") or rep.get("en"), "kind": "natural" if kind == "mixed" else kind,
                    "heritage": kind, "rule": "world_heritage", "rank": 0,
                    "metrics": {"inscribed": min(years) if years else None, "criteria": crits, "whs_id": base,
                                "components": len(items), "wikidata": named.get("qid")},
                    "x": round(x, 1), "y": round(y, 1), "cell": cell, "cells": None, "county": st["fips"], "cbsa": city_of.get(cell),
                    "state": st["abbr"], "country": st["country"], "curated": False})
    out.sort(key=lambda o: (o["metrics"]["inscribed"] or 9999, o["name"]))
    for k, o in enumerate(out, 1):
        o["rank"] = k
    counts = defaultdict(int)
    for o in out:
        counts[o["country"]] += 1
    print(f"    {len(out)} World Heritage sites: {dict(counts)}")
    write_web("wonders.json", {
        "version": 1, "vintage": {"heritage": f"Wikidata, queried {wd.get('as_of')}"}, "sources": ["wikidata"],
        "rules": [{"id": "world_heritage", "kind": "landmark", "kinds": ["natural", "landmark"], "year": None,
                   "text": f"{GROUP}의 유네스코 세계유산 전부(위키데이터의 세계유산 지정 Q9259 + 세계유산 번호). 여러 구성 유산으로 된 곳은 한 번만 세고 "
                           "대표 지점에 둔다. 기준 (vii)-(x)만 있으면 자연유산, 둘 다 있으면 복합유산(자연으로 표시), 나머지는 문화유산. "
                           "순서는 등재 연도순."}],
        "national": {"world_heritage": len(out), "by_country": dict(counts)},
        "wonders": out,
    })
