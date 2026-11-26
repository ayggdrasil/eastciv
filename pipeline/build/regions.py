"""Helpers (not a builder): the map's first-level divisions from Natural Earth, cleaned up and named in Korean.

* Hong Kong's 18 districts are merged into one Special Administrative Region (as Macau already is).
* Crimea and Sevastopol are left as Ukraine's (foreign) land, matching Natural Earth's admin-0 layer and UN General
  Assembly resolution 68/262; the GDP grid (Kummu et al.) also counts 83 Russian regions without them.
* Korean names come from Natural Earth's name_ko, with fixes for duplicates and recent renamings.
"""

from __future__ import annotations

import re

from ..core.region import COUNTRIES

EXCLUDE = {("RUS", "Crimea"), ("RUS", "Sevastopol")}

# (iso3, Natural Earth name) → Korean name
KO_FIX = {
    ("KOR", "Gangwon"): "강원특별자치도",
    ("KOR", "North Jeolla"): "전북특별자치도",
    ("CHN", "Shaanxi"): "산시성(섬서)",
    ("CHN", "Shanxi"): "산시성(산서)",
    ("CHN", "Inner Mongol"): "내몽골 자치구",
    ("RUS", "Moskovskaya"): "모스크바주",
    ("RUS", "Moskva"): "모스크바",
    ("RUS", "Altay"): "알타이 지방",
    ("RUS", "Gorno-Altay"): "알타이 공화국",
    ("RUS", "City of St. Petersburg"): "상트페테르부르크",
    ("RUS", "Yevrey"): "유대인 자치주",
    ("RUS", "Chita"): "자바이칼 지방",
    ("RUS", "Maga Buryatdan"): "마가단주",
    ("RUS", "Nizhegorod"): "니즈니노브고로드주",
    ("JPN", "Hokkaidō"): "홋카이도",
}
EN_FIX = {("RUS", "Maga Buryatdan"): "Magadan", ("CHN", "Inner Mongol"): "Inner Mongolia"}

# Korean short names (labels where space is tight)
SHORT_FIX = {
    "충청남도": "충남", "충청북도": "충북", "전라남도": "전남", "전북특별자치도": "전북", "경상남도": "경남", "경상북도": "경북",
    "강원특별자치도": "강원", "제주특별자치도": "제주", "세종특별자치시": "세종", "홋카이도": "홋카이도", "함경북도": "함북",
    "함경남도": "함남", "평안북도": "평북", "평안남도": "평남", "황해북도": "황북", "황해남도": "황남",
    "산시성(섬서)": "산시(섬서)", "산시성(산서)": "산시(산서)", "유대인 자치주": "유대인 자치주", "모스크바주": "모스크바주",
    "레닌그라드주": "레닌그라드주",
}
SUFFIXES = ["특별자치도", "특별자치시", "특별시", "광역시", "직할시", "특별시", " 좡족 자치구", " 후이족 자치구", " 위구르 자치구",
            " 자치구", " 공화국", " 지방", "자치구", "성", "현", "부", "도", "시", "주"]


def short_ko(iso3: str, name_ko: str) -> str:
    if name_ko in SHORT_FIX:
        return SHORT_FIX[name_ko]
    s = name_ko
    for suf in SUFFIXES:
        if s.endswith(suf) and len(s) - len(suf) >= 2:
            s = s[: -len(suf)]
            break
    return s.strip()


def _ko(p) -> str:
    key = (p["iso3"], p["name"])
    if key in KO_FIX:
        return KO_FIX[key]
    ko = p.get("name_ko") or p.get("name_en") or p["name"]
    if p["iso3"] == "RUS" and (p.get("type_en") == "Region") and not re.search(r"(주|지방|공화국|자치구)$", ko):
        ko += "주"
    if p["iso3"] == "RUS" and (p.get("type_en") == "Territory") and not ko.endswith("지방"):
        ko += " 지방"
    return ko


def load_provinces(ne: dict) -> list[dict]:
    """The map's provinces (states), in country order (core/region.py) and then by English name."""
    order = {c["iso3"]: k for k, c in enumerate(COUNTRIES)}
    out, hk = [], None
    for p in ne["provinces"]:
        if (p["iso3"], p["name"]) in EXCLUDE:
            continue
        if p["a3"] == "HKG":
            if hk is None:
                hk = {**p, "code": "CN-HK", "iso_3166_2": "CN-HK", "name": "Hong Kong", "name_en": "Hong Kong",
                      "name_ko": "홍콩", "type_en": "Special Administrative Region", "polys": [], "label": [114.17, 22.32]}
                out.append(hk)
            hk["polys"] += p["polys"]
            continue
        if p["a3"] == "MAC":
            p = {**p, "name": "Macau", "name_en": "Macau", "name_ko": "마카오", "type_en": "Special Administrative Region",
                 "iso_3166_2": "CN-MO"}
        if not p.get("name") and not p.get("name_en"):
            continue  # a nameless sliver in Natural Earth (an islet off Yamal): its land joins the nearest province
        out.append(p)
    for p in out:
        p["rings"] = [pl[0] for pl in p["polys"]]  # exteriors (extent, labels)
        p["name_en"] = EN_FIX.get((p["iso3"], p["name"]), p.get("name_en") or p["name"])
        p["ko"] = _ko(p)
        p["short"] = short_ko(p["iso3"], p["ko"])
        p["id"] = p.get("iso_3166_2") or p["code"]
    out.sort(key=lambda p: (order[p["iso3"]], p["name_en"]))
    # Short names must be unique (cities list their provinces by them): within one country use the full name,
    # across countries add the country.
    from collections import Counter
    cshort = {c["iso3"]: c["short"] for c in COUNTRIES}
    dup = Counter(p["short"] for p in out)
    for s_ in [k for k, v in dup.items() if v > 1]:
        group = [p for p in out if p["short"] == s_]
        same = Counter(p["iso3"] for p in group)
        for p in group:
            p["short"] = p["ko"] if same[p["iso3"]] > 1 else f"{s_}({cshort[p['iso3']]})"
    seen = set()
    for p in out:  # ids must be unique (Natural Earth leaves a few ISO codes blank)
        if p["id"] in seen or not p["id"] or p["id"] == "-99":
            p["id"] = p["code"]
        seen.add(p["id"])
    return out
