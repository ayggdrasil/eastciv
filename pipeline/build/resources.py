"""resources.json: power plants (WRI), mines and oil/gas fields (Wikidata), rice paddies (ESA CCI irrigated cropland)."""

from __future__ import annotations

import math
import re
from collections import defaultdict

from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.store import load_interim, write_web
from ..core.paths import WEB_DATA
from .energy import PLANT_TYPES, select_plants
import json

REQUIRES = ["_world", "wri_power", "wikidata", "cities.json", "states.json"]
PRODUCES = ["resources.json"]

RICE_MIN_PCT = 50
RICE_COUNTRIES = {"CHN", "JPN", "KOR", "PRK"}

# Wikidata mines → type, by keyword in the item's class labels, products and English name (first match wins).
MINERALS = [
    ("oil", "energy", "유전", "🛢️", "#3a2f2a", [r"\boil field\b", r"\boilfield\b", r"\bpetroleum\b"]),
    ("gas", "energy", "가스전", "🔥", "#8fb3c9", [r"\bgas field\b", r"\bnatural gas\b", r"\bgas condensate\b"]),
    ("coal_mine", "mineral", "탄광", "⛏️", "#4a4038", [r"\bcoal\b", r"\blignite\b", r"\banthracite\b"]),
    ("gold", "mineral", "금광", "🥇", "#d4af37", [r"\bgold\b"]),
    ("diamond", "mineral", "다이아몬드 광산", "💎", "#9fe3f0", [r"\bdiamond"]),
    ("platinum", "mineral", "백금·팔라듐 광산", "💍", "#9fb4c7", [r"\bplatinum\b", r"\bpalladium\b"]),
    ("nickel", "mineral", "니켈 광산", "🔘", "#8f9a7a", [r"\bnickel\b"]),
    ("copper", "mineral", "구리 광산", "🥉", "#b87333", [r"\bcopper\b"]),
    ("iron", "mineral", "철광산", "⛓️", "#8a4b2a", [r"\biron\b", r"\bmagnetite\b", r"\bhematite\b"]),
    ("rare_earths", "mineral", "희토류 광산", "🧲", "#b05fc7", [r"\brare.earth", r"\bniobium\b", r"\btantalum\b"]),
    ("uranium", "mineral", "우라늄 광산", "⚛️", "#6fcf3f", [r"\buranium\b"]),
    ("silver", "mineral", "은광", "🥈", "#b8c0c8", [r"\bsilver\b"]),
    ("lead_zinc", "mineral", "납·아연 광산", "🪨", "#7d8a99", [r"\blead\b", r"\bzinc\b"]),
    ("molybdenum", "mineral", "몰리브덴·텅스텐 광산", "🔩", "#6f7f8f", [r"\bmolybdenum\b", r"\btungsten\b", r"\btin\b"]),
    ("mine", "mineral", "기타 광산", "⚒️", "#9a8a6a", [r"\bmine\b", r"\bquarry\b", r"\bpit\b"]),
]
COUNTRY_KO = {"KOR": "한국", "PRK": "북한", "CHN": "중국", "JPN": "일본", "RUS": "러시아", "MNG": "몽골"}


def build() -> None:
    w = load_interim("_world")
    wri = load_interim("wri_power")
    wd = load_interim("wikidata")
    cities = json.loads((WEB_DATA / "cities.json").read_text())
    states = json.loads((WEB_DATA / "states.json").read_text())
    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    owner, water = w["owner"], w["water"]
    abbr = [s["abbr"] for s in states]
    city_of = {}
    for c in cities:
        for j in c["footprint"]:
            city_of.setdefault(j, c["id"])
        city_of.setdefault(c["cell"], c["id"])

    def land_cell(lon, lat, reach=2):
        x, y = proj(lon, lat)
        c = grid.cell_at(x, y)
        if c < 0:
            return -1
        if owner[c] >= 0:
            return c
        seen, frontier = {c}, {c}
        for _ in range(reach):
            frontier = {j for f in frontier for j in grid.neighbours(f)} - seen
            seen |= frontier
        cand = [j for j in seen if owner[j] >= 0]
        return min(cand, key=lambda j: math.dist(grid.center(*grid.col_row(j)), (x, y))) if cand else -1

    types, items = [], []
    for t in PLANT_TYPES:
        types.append({"id": t["id"], "name": t["name"], "category": "energy", "emoji": t["emoji"], "icon": f"r-{t['id']}",
                      "color": t["color"], "unit": "MW", "description": t["rule"] + " 값은 설비용량(MW, WRI 2021).", "source": "wri_power"})
    for s in select_plants(wri["plants"], lambda lon, lat: land_cell(lon, lat)):
        x, y = proj(s["lon"], s["lat"])
        items.append({"type": s["type"], "name": s["name"], "x": round(x, 1), "y": round(y, 1), "cell": s["cell"], "value": s["mw"],
                      "detail": s["detail"], "state": abbr[owner[s["cell"]]], "cbsa": city_of.get(s["cell"]), "country": s["iso3"]})

    for tid, cat, name, emoji, color, _ in MINERALS:
        desc = ("위키데이터에 좌표와 함께 실린 유전" if tid == "oil" else "위키데이터에 좌표와 함께 실린 가스전" if tid == "gas"
                else f"위키데이터에 좌표와 함께 실린 {name}") + ". 생산량 자료가 없어 크기 순위는 없고, 위키데이터에 실린 곳만 보인다(나라마다 충실도가 다르다)."
        types.append({"id": tid, "name": name, "category": cat, "emoji": emoji, "icon": f"r-{tid}", "color": color, "unit": "site",
                      "description": desc, "source": "wikidata"})
    pats = [(tid, [re.compile(p, re.I) for p in ps]) for tid, *_, ps in MINERALS]
    seen_cells = defaultdict(int)
    for it in wd.get("mines", []):
        text = " ".join((it.get("types") or []) + (it.get("products") or []) + [it.get("en") or ""])
        tid = next((t for t, ps in pats if any(p.search(text) for p in ps)), "mine")
        cell = land_cell(it["lon"], it["lat"], reach=1)
        if cell < 0:
            continue
        seen_cells[(tid, cell)] += 1
        if seen_cells[(tid, cell)] > 1:
            continue  # one icon per type per hex
        x, y = proj(it["lon"], it["lat"])
        prod = ", ".join(it.get("products") or [])
        items.append({"type": tid, "name": it.get("ko") or it.get("en") or it["qid"], "x": round(x, 1), "y": round(y, 1), "cell": cell,
                      "value": None, "detail": f"{prod + ' · ' if prod else ''}위키데이터 {it['qid']}", "state": abbr[owner[cell]],
                      "cbsa": city_of.get(cell), "country": it.get("iso3"), "qid": it["qid"]})

    types.append({"id": "rice", "name": "논 (관개 농지)", "category": "agri", "emoji": "🌾", "icon": "r-rice", "color": "#b9d36a", "unit": "% of hex",
                  "description": f"한국·북한·중국·일본에서 관개 농지(ESA CCI 등급 20: 동아시아에서는 대부분 논)가 육각형 땅의 {RICE_MIN_PCT}% 이상인 곳. 값은 그 비율(%).",
                  "source": "esa_cci_lc"})
    irr = w["extra_pct"]["irrigated"]
    for i, o in enumerate(owner):
        if o >= 0 and irr[i] >= RICE_MIN_PCT and w["provinces"][o]["iso3"] in RICE_COUNTRIES:
            x, y = grid.center(*grid.col_row(i))
            items.append({"type": "rice", "name": f"{states[o]['name']}의 논", "x": round(x, 1), "y": round(y, 1), "cell": i, "value": irr[i],
                          "detail": f"관개 농지 {irr[i]}%", "state": abbr[o], "cbsa": city_of.get(i), "country": w["provinces"][o]["iso3"]})

    used = {it["type"] for it in items}
    types = [t for t in types if t["id"] in used]
    summary_nat, summary_states = {}, defaultdict(dict)
    for t in types:
        its = [it for it in items if it["type"] == t["id"]]
        additive = t["unit"] == "MW"
        summary_nat[t["id"]] = {"count": len(its), "value": sum(it["value"] or 0 for it in its) if additive else None, "unit": t["unit"]}
        for it in its:
            d = summary_states[it["state"]].setdefault(t["id"], {"count": 0, "value": 0 if additive else None, "unit": t["unit"]})
            d["count"] += 1
            if additive:
                d["value"] += it["value"] or 0
    print("    " + ", ".join(f"{t['id']} {summary_nat[t['id']]['count']}" for t in types))
    write_web("resources.json", {"types": types, "items": items, "summary": {
        "note": "지도에 그린 곳만의 합계(유형마다 기준이 있다). 그 지역의 전체 설비용량이나 매장량이 아니다.",
        "national": summary_nat, "states": dict(summary_states)}})
