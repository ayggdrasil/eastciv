"""trade.json: goods trade between the countries (UN Comtrade 2024) as routes between their biggest cities."""

from __future__ import annotations

import heapq
import json
import math
from collections import defaultdict

from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.paths import WEB_DATA
from ..core.region import BY_ISO3, TRADE_MIN_USD, TRADE_NOTE, TRADE_SOURCE, TRADE_ZONE_NAME, TRADE_ZONES
from ..core.store import load_interim, write_web

REQUIRES = ["_world", "comtrade", "imf_trade", "cities.json", "infrastructure.json"]
PRODUCES = ["trade.json"]

ZONES = TRADE_ZONES
ZONE_NAME = TRADE_ZONE_NAME
ANCHOR_CITY = {"HKG": "홍콩"}  # an economy inside a member country: anchored on this city
HS_KO = {
    "01": "산 동물", "02": "육류", "03": "수산물", "04": "낙농품", "07": "채소", "08": "과일", "10": "곡물", "12": "유지 종자", "15": "동식물성 유지",
    "16": "육·어류 조제품", "17": "당류", "19": "곡물 조제품", "21": "기타 조제 식품", "22": "음료·주류", "24": "담배", "25": "소금·석재·시멘트",
    "26": "광석", "27": "광물성 연료(석유·가스·석탄)", "28": "무기 화학품", "29": "유기 화학품", "30": "의약품", "31": "비료", "32": "염료·도료",
    "33": "화장품·향료", "34": "비누·세제", "38": "기타 화학 제품", "39": "플라스틱", "40": "고무", "44": "목재", "47": "펄프", "48": "종이",
    "52": "면", "54": "인조 필라멘트", "55": "인조 단섬유", "61": "편직 의류", "62": "직물 의류", "63": "기타 섬유 제품", "64": "신발",
    "68": "석제품", "69": "도자기", "70": "유리", "71": "귀금속·보석", "72": "철강", "73": "철강 제품", "74": "구리", "75": "니켈",
    "76": "알루미늄", "79": "아연", "81": "기타 비금속", "84": "기계·컴퓨터", "85": "전기·전자 기기(반도체 포함)", "86": "철도 차량",
    "87": "자동차·부품", "88": "항공기", "89": "선박", "90": "광학·정밀 기기", "93": "무기", "94": "가구·조명", "95": "완구·운동 용품",
    "96": "잡제품", "99": "기타",
}


def build() -> None:
    w = load_interim("_world")
    ct = load_interim("imf_trade" if TRADE_SOURCE == "imf" else "comtrade")
    cities = json.loads((WEB_DATA / "cities.json").read_text())
    infra = json.loads((WEB_DATA / "infrastructure.json").read_text())
    grid, proj, owner, water = HexGrid(**w["grid"]), MapProjection(**w["projection"]), w["owner"], w["water"]
    year = ct["year"]

    # Pair values: the larger of the two sides' reports (each side's exports + imports with the other).
    rep_total = defaultdict(float)
    for f in ct["flows"]:
        if f["partner"]:
            rep_total[(f["reporter"], f["partner"], f["flow"])] += f["usd"] or 0
    pair = {}
    for a in ZONES:
        for b in ZONES:
            if a >= b:
                continue
            ab = rep_total.get((a, b, "X"), 0) + rep_total.get((a, b, "M"), 0)
            ba = rep_total.get((b, a, "X"), 0) + rep_total.get((b, a, "M"), 0)
            v = max(ab, ba)
            if v > 0:
                pair[(a, b)] = (v, "reported by " + (a if ab >= ba else b))
    chap = defaultdict(float)
    for r in ct["chapters"]:
        a, b = sorted((r["reporter"], r["partner"]))
        chap[(a, b, r["hs"])] += r["usd"] or 0

    # Anchors: each zone's biggest city.
    anchor = {}
    for z in ZONES:
        if z in ANCHOR_CITY:
            c = next((c for c in cities if c["name"] == ANCHOR_CITY[z]), None)
        else:
            c = next((c for c in cities if c["country"] == z), None)
        if c:
            anchor[z] = {"cell": c["cell"], "x": c["x"], "y": c["y"], "city": c["id"]}

    # Paths: cheapest chain of neighbouring cells (expressway < highway < rail < land < sea < foreign land).
    link_cost = {}
    for a, b, cls, *_ in infra["roads"]:
        link_cost[(a, b)] = min(link_cost.get((a, b), 9), 0.35 if cls == 0 else 0.5)
    for a, b, tier in infra["rail"]:
        link_cost[(a, b)] = min(link_cost.get((a, b), 9), 0.55)

    def step(u, v):
        k = (u, v) if u < v else (v, u)
        if k in link_cost:
            return link_cost[k]
        if water[v]:
            return 0.8 if water[u] or True else 1.0
        if owner[v] == -2:
            return 4.0
        return 1.2

    def path(a, b):
        dist, prev = {a: 0.0}, {}
        pq = [(0.0, a)]
        bx, by = grid.center(*grid.col_row(b))
        while pq:
            d, u = heapq.heappop(pq)
            if u == b:
                break
            if d > dist[u]:
                continue
            for v in grid.neighbours(u):
                nd = d + step(u, v)
                if nd < dist.get(v, 1e18):
                    dist[v] = nd
                    prev[v] = u
                    vx, vy = grid.center(*grid.col_row(v))
                    heapq.heappush(pq, (nd, v))
        out, u = [b], b
        while u != a and u in prev:
            u = prev[u]
            out.append(u)
        return out[::-1]

    routes = []
    for (a, b), (v, src) in sorted(pair.items(), key=lambda kv: -kv[1][0]):
        if a not in anchor or b not in anchor or v < TRADE_MIN_USD:
            continue
        p = path(anchor[a]["cell"], anchor[b]["cell"])
        sea = sum(1 for c in p if water[c]) / max(1, len(p))
        top = sorted(((u, hs) for (x, y, hs), u in chap.items() if (x, y) == (a, b) and hs not in ("TOTAL", "99")), reverse=True)
        mode = "water" if sea >= 0.3 else "rail"
        ax, ay, bx, by = anchor[a]["x"], anchor[a]["y"], anchor[b]["x"], anchor[b]["y"]
        routes.append({"a": a, "b": b, "rank": 0, "value_musd": round(v / 1e6, 1), "tons_k": None, "tmiles_m": None,
                       "modes": {mode: 1.0}, "top_mode": mode, "top_commodity": top[0][1] if top else None,
                       "top_commodities": [[hs, round(u / 1e6, 1)] for u, hs in top[:5]],
                       "dist_km": round(math.hypot(bx - ax, by - ay)), "path": p, "reported_by": src})
    for k, r in enumerate(routes, 1):
        r["rank"] = k
    zones = []
    for z in ZONES:
        partners = sorted(((b if a == z else a, round(v / 1e6, 1)) for (a, b), (v, _) in pair.items() if z in (a, b)), key=lambda t: -t[1])
        zones.append({"id": z, "faf": [z], "name": ZONE_NAME.get(z) or BY_ISO3[z]["name"], "short": ZONE_NAME.get(z) or BY_ISO3[z]["short"],
                      "kind": "country", "states": [], "cities": [anchor[z]["city"]] if z in anchor else [], "counties": 0,
                      "anchor": anchor.get(z), "partners": [[p, v, "multiple"] for p, v in partners[:5]],
                      "totals_musd": {"other_zones": round(sum(v for _, v in partners), 1)}})
    used = {r["top_commodity"] for r in routes} | {hs for r in routes for hs, _ in r["top_commodities"]}
    print(f"    {len(routes)} routes; largest: " + ", ".join(f"{r['a']}-{r['b']} ${r['value_musd'] / 1e3:.0f}B" for r in routes[:5]))
    write_web("trade.json", {
        "version": 1, "vintage": f"IMF IMTS {year}" if TRADE_SOURCE == "imf" else f"UN Comtrade {year}", "year": year,
        "sources": ["imf_trade" if TRADE_SOURCE == "imf" else "comtrade"],
        "rule": TRADE_NOTE.format(year=year),
        "path_note": "교역 통계에는 경로가 없다: 선은 두 나라의 가장 큰 도시를 고속도로·철도·바닷길을 따라 이은 그림일 뿐이다.",
        "units": {"value_musd": "백만 미국 달러(명목)"},
        "modes": [{"id": "truck", "name": "도로"}, {"id": "rail", "name": "철도·육로"}, {"id": "water", "name": "바닷길"}, {"id": "air", "name": "항공"},
                  {"id": "multiple", "name": "여러 수단"}, {"id": "pipeline", "name": "파이프라인"}, {"id": "other", "name": "기타"}],
        "commodities": {hs: HS_KO.get(hs, f"HS {hs}") for hs in sorted(h for h in used if h)},
        "national_musd": {}, "zones": zones, "routes": routes,
    })
