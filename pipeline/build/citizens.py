"""citizens.json: the people of each country (World Bank), shown as figure rows in the City View.

There is no city-level age or occupation data for the six countries in one consistent source, so every city shows its
country's national mix, and the file says so; the comparison bar is the whole region.
"""

from __future__ import annotations

import json

from ..core.paths import WEB_DATA
from ..core.region import COUNTRIES
from ..core.store import load_interim, write_web

REQUIRES = ["worldbank", "cities.json"]
PRODUCES = ["citizens.json"]
FIG = {"workforce": 20, "age": 10}


def lr(shares, keys, n):
    tot = sum(shares[k] for k in keys)
    raw = [shares[k] / tot * n for k in keys]
    out = [int(v) for v in raw]
    order = sorted(range(len(keys)), key=lambda j: -(raw[j] - out[j]))
    for j in order[: n - sum(out)]:
        out[j] += 1
    return dict(zip(keys, out))


def build() -> None:
    wb = load_interim("worldbank")["latest"]
    cities = json.loads((WEB_DATA / "cities.json").read_text())
    rows, pops = {}, {}
    for c in COUNTRIES:
        iso = c["iso3"]
        v = lambda code: (wb.get(iso, {}).get(code) or {}).get("value")
        y = lambda code: (wb.get(iso, {}).get(code) or {}).get("year")
        pop = v("SP.POP.TOTL")
        lab = v("SL.TLF.TOTL.IN")
        row = {}
        ag, ind, srv = v("SL.AGR.EMPL.ZS"), v("SL.IND.EMPL.ZS"), v("SL.SRV.EMPL.ZS")
        if None not in (ag, ind, srv) and lab:
            sh = {"farmer": ag / 100, "maker": ind / 100, "service": srv / 100}
            tot = sum(sh.values())
            sh = {k: s / tot for k, s in sh.items()}
            row["workforce"] = {"total": round(lab), "counts": {k: round(s * lab) for k, s in sh.items()}, "shares": {k: round(s, 3) for k, s in sh.items()},
                                "figures": lr(sh, list(sh), FIG["workforce"]), "year": y("SL.AGR.EMPL.ZS")}
        a0, a1, a2 = v("SP.POP.0014.TO.ZS"), v("SP.POP.1564.TO.ZS"), v("SP.POP.65UP.TO.ZS")
        if None not in (a0, a1, a2) and pop:
            sh = {"child": a0 / 100, "midlife": a1 / 100, "elder": a2 / 100}
            tot = sum(sh.values())
            sh = {k: s / tot for k, s in sh.items()}
            row["age"] = {"total": round(pop), "counts": {k: round(s * pop) for k, s in sh.items()}, "shares": {k: round(s, 3) for k, s in sh.items()},
                          "figures": lr(sh, list(sh), FIG["age"]), "median": None, "year": y("SP.POP.0014.TO.ZS"),
                          "life_expectancy": v("SP.DYN.LE00.IN"), "fertility": v("SP.DYN.TFRT.IN")}
        row["urban_share"] = v("SP.URB.TOTL.IN.ZS")
        rows[iso] = row
        pops[iso] = pop or 0
    # region mix, population-weighted (the comparison bar)
    national = {}
    for rid in ("workforce", "age"):
        tot = sum(rows[i][rid]["total"] for i in rows if rid in rows[i])
        keys = next(iter(rows[i][rid]["shares"] for i in rows if rid in rows[i]))
        counts = {k: sum(rows[i][rid]["counts"][k] for i in rows if rid in rows[i]) for k in keys}
        national[rid] = {"total": tot, "counts": counts, "shares": {k: round(counts[k] / tot, 3) for k in keys},
                         "figures": lr({k: counts[k] / tot for k in keys}, list(keys), FIG[rid])}
    out = {c["id"]: {**rows.get(c["country"], {}), "country": c["country"], "specialists": [], "reliable": True, "national_only": True}
           for c in cities}
    write_web("citizens.json", {
        "version": 1, "vintage": "세계은행 WDI (나라 전체)", "year": 2025, "sources": ["worldbank"], "figures": FIG,
        "rows": {"workforce": "산업별 취업자 (나라 전체, ILO 모형 추정)", "age": "연령대별 인구 (나라 전체)"},
        "groups": {
            "workforce": [{"key": "farmer", "label": "농림어업", "lines": "SL.AGR.EMPL.ZS", "icon": "c-farmer"},
                          {"key": "maker", "label": "광공업·건설", "lines": "SL.IND.EMPL.ZS", "icon": "c-maker"},
                          {"key": "service", "label": "서비스업", "lines": "SL.SRV.EMPL.ZS", "icon": "c-service"}],
            "age": [{"key": "child", "label": "0–14세", "lines": "SP.POP.0014.TO.ZS", "icon": "c-child"},
                    {"key": "midlife", "label": "15–64세", "lines": "SP.POP.1564.TO.ZS", "icon": "c-midlife"},
                    {"key": "elder", "label": "65세 이상", "lines": "SP.POP.65UP.TO.ZS", "icon": "c-elder"}],
        },
        "rule": {"specialist_high": 1.5, "specialist_low": 0.67, "text": "도시별 자료가 없어 각 도시는 그 나라 전체의 구성을 보여 준다."},
        "national": national, "countries": rows, "cities": out,
    })
