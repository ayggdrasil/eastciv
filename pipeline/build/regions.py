"""Helpers (not a builder): the map's first-level divisions from Natural Earth, cleaned up and named in Korean.

The region profile (core/regions/*.py) says what to change:
* MERGE_A3: map units merged into one province (Hong Kong's 18 districts → one Special Administrative Region).
* EXCLUDE: provinces left out (Crimea and Sevastopol on the Northeast Asia map: Ukraine's foreign land, matching
  Natural Earth's admin-0 layer and UN General Assembly resolution 68/262).
* GROUPING: a country's provinces merged by Natural Earth's "region" field (France's départements → régions) or into
  one province (Singapore).
* Provinces whose label point lies outside the region window (overseas territories) are dropped.
* Korean names come from Natural Earth's name_ko, with fixes for duplicates and recent renamings.
"""

from __future__ import annotations

import re

from ..core.region import (BY_ISO3, COUNTRIES, EXCLUDE, GROUP_KEY, GROUP_KO, GROUPING, KO_SUFFIX, MERGE_A3, in_province_window)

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
    ("UKR", "Kiev"): "키이우주",
    ("UKR", "Kiev City"): "키이우",
    ("UKR", "Crimea"): "크림 자치 공화국",
    ("UKR", "Sevastopol"): "세바스토폴",
    ("BLR", "Minsk"): "민스크주",
    ("BLR", "City of Minsk"): "민스크",
    ("UKR", "Kherson"): "헤르손주",
    ("HRV", "Zagrebacka"): "자그레브주",
    ("HRV", "Grad Zagreb"): "자그레브",
    ("BEL", "Luxembourg"): "뤽상부르주",
    ("IND", "Dadra and Nagar Haveli and Daman and Diu"): "다드라 나가르하벨리 다만 디우",
    ("IND", "Andaman and Nicobar"): "안다만 니코바르 제도",
    ("YEM", "Sana'a"): "사나주",
    ("SAH", "Western Sahara"): "서사하라",
    ("SLE", "Western"): "서부 지역",
    ("COD", "Orientale"): "오리앙탈",
    ("ETH", "Southern Nations, Nationalities and Peoples"): "남부 민족주",
    # Madagascar: Natural Earth gives several regions the name of their former province
    ("MDG", "Analanjirofo"): "아날란지로포", ("MDG", "Atsinanana"): "아치나나나", ("MDG", "Alaotra-Mangoro"): "알라오트라망고로",
    ("MDG", "Analamanga"): "아날라망가", ("MDG", "Bongolava"): "봉골라바", ("MDG", "Vakinankaratra"): "바키난카라트라",
    ("MDG", "Itasy"): "이타시", ("MDG", "Amoron'i Mania"): "아모로니마니아", ("MDG", "Haute Matsiatra"): "오트마치아트라",
    ("YEM", "Amanat Al Asimah"): "사나",
    ("OMN", "Al Batnah North"): "북바티나",
    # Natural Earth names three Vietnamese provinces after their regions (the ISO codes give them away).
    ("VNM", "Đông Nam Bộ"): "동나이성",
    ("VNM", "Đông Bắc"): "박깐성",
    ("VNM", "Đồng Bằng Sông Hồng"): "흥옌성",
    # The world map: provinces of the Americas, Oceania and Central Asia. City and province of the same name are told
    # apart; territories are 준주 (Natural Earth writes 준); renamed units take their current names.
    ("ARG", "Buenos Aires"): "부에노스아이레스주", ("ARG", "Ciudad de Buenos Aires"): "부에노스아이레스 자치시",
    ("PER", "Lima"): "리마주", ("PER", "Lima Province"): "리마 수도권",
    ("KAZ", "Almaty"): "알마티주", ("KAZ", "Almaty City"): "알마티", ("KAZ", "Astana"): "아스타나",
    ("KAZ", "East Kazakhstan"): "동카자흐스탄주", ("KAZ", "West Kazakhstan"): "서카자흐스탄주",
    ("KAZ", "North Kazakhstan"): "북카자흐스탄주", ("KAZ", "South Kazakhstan"): "투르키스탄주",
    ("CAN", "Yukon"): "유콘 준주", ("CAN", "Nunavut"): "누나부트 준주", ("CAN", "Northwest Territories"): "노스웨스트 준주",
    ("AUS", "Northern Territory"): "노던 준주", ("AUS", "Australian Capital Territory"): "오스트레일리아 수도 준주",
    ("AUS", "Jervis Bay Territory"): "저비스베이 준주", ("AUS", "Macquarie Island"): "매쿼리섬", ("AUS", "Lord Howe Island"): "로드하우섬",
    ("MEX", "México"): "멕시코주", ("MEX", "Distrito Federal"): "멕시코시티",
    ("BRA", "Distrito Federal"): "브라질리아 연방구",
    ("VEN", "Distrito Capital"): "카라카스 수도구", ("VEN", "Dependencias Federales"): "연방 속령",
    ("CHL", "Región Metropolitana de Santiago"): "산티아고 수도주",
    ("UZB", "Tashkent"): "타슈켄트",  # the city (the region around it is "Tashkent Region")
}
EN_FIX = {("RUS", "Maga Buryatdan"): "Magadan", ("CHN", "Inner Mongol"): "Inner Mongolia",
          ("VNM", "Đông Nam Bộ"): "Đồng Nai", ("VNM", "Đông Bắc"): "Bắc Kạn", ("VNM", "Đồng Bằng Sông Hồng"): "Hưng Yên"}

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


# Outside China, Japan, the Koreas, Russia and Mongolia only spaced suffixes are dropped ("술라웨시" keeps its 시,
# "리아우 제도" its 도), plus each country's own province word.
OTHER_SUFFIXES = [" 지방", " 지역", " 구", " 현", " 주", " 자치주"]
COUNTRY_SUFFIX = {"VNM": ["성"], "LKA": ["주"], "UKR": ["주"], "BLR": ["주"], "PRT": ["현"], "CYP": ["구"], "MDA": ["구"], "SRB": ["구"],
                  "HRV": ["주"], "BEL": ["주"], "MMR": [" 구"],
                  "ARE": [" 토후국"], "ISR": ["구"], "MAR": [" 지방"], "MDG": [" 지방"], "MWI": [" 현"], "UGA": [" 구"]}


def short_ko(iso3: str, name_ko: str) -> str:
    if name_ko in SHORT_FIX:
        return SHORT_FIX[name_ko]
    s = name_ko
    sufs = SUFFIXES if iso3 in ("KOR", "PRK", "CHN", "JPN", "RUS", "MNG") else OTHER_SUFFIXES + COUNTRY_SUFFIX.get(iso3, [])
    for suf in sufs:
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
    suf = KO_SUFFIX.get(p["iso3"])
    if suf and p.get("type_en") in ("Region", "Province", "Oblast") and not ko.endswith(suf):
        ko += suf
    return ko


def _merge(group: list[dict], spec: dict) -> dict:
    """One province from several Natural Earth units (their polygons together)."""
    first = group[0]
    p = {**first, **{k: v for k, v in spec.items() if k != "ko"}, "polys": [pl for g in group for pl in g["polys"]]}
    if "ko" in spec:
        p["name_ko"] = spec["ko"]
    if "label" not in spec:  # the label of the biggest unit
        p["label"] = max(group, key=lambda g: sum(len(pl[0]) for pl in g["polys"])).get("label")
    return p


def _slug(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").upper()[:24]


# Natural Earth labels two newer Afghan provinces with the names of the ones they were split from (2004): told apart by
# their label latitude.
SPLIT_FIX = {("AFG", "Uruzgan", 33.8): ("Daykundi", "다이쿤디", "AF-DAY"), ("AFG", "Parwan", 35.3): ("Panjshir", "판지시르", "AF-PAN"),
             # Mozambique: the province and the capital city are both "Maputo" (and share an ISO code)
             ("MOZ", "Maputo", -25.6): ("Maputo Province", "마푸투주", "MZ-L"), ("MOZ", "Maputo", -25.9): ("Maputo City", "마푸투", "MZ-MPM"),
             # Uzbekistan: Tashkent Region and Tashkent City
             ("UZB", "Tashkent", 41.2): ("Tashkent Region", "타슈켄트주", "UZ-TO"), ("UZB", "Tashkent", 41.3): ("Tashkent", "타슈켄트", "UZ-TK")}


def load_provinces(ne: dict) -> list[dict]:
    """The map's provinces (states), in country order (core/region.py) and then by English name."""
    order = {c["iso3"]: k for k, c in enumerate(COUNTRIES)}
    out, merged, grouped = [], {}, {}
    dropped = []
    for p in ne["provinces"]:
        fix = SPLIT_FIX.get((p["iso3"], p["name"], round(p["label"][1], 1))) if p.get("label") else None
        if fix:
            p = {**p, "name": fix[0], "name_en": fix[0], "name_ko": fix[1], "iso_3166_2": fix[2]}
        if (p["iso3"], p["name"]) in EXCLUDE or (p["a3"], p["name"]) in EXCLUDE:
            continue
        if p.get("label") and not in_province_window(*p["label"]):
            dropped.append(p["name"])  # overseas: Réunion, the Azores, the Canaries ...
            continue
        if p["a3"] in MERGE_A3:
            if p["a3"] not in merged:
                merged[p["a3"]] = []
                out.append(("merge", p["a3"]))
            merged[p["a3"]].append(p)
            continue
        mode = GROUPING.get(p["iso3"])
        if mode:
            key = p["iso3"] if mode == "country" else (GROUP_KEY.get(p["iso3"], lambda q: q.get("region"))(p) or p["name"])
            if (p["iso3"], key) not in grouped:
                grouped[(p["iso3"], key)] = []
                out.append(("group", (p["iso3"], key)))
            grouped[(p["iso3"], key)].append(p)
            continue
        if not p.get("name") and not p.get("name_en"):
            continue  # a nameless sliver in Natural Earth (an islet off Yamal): its land joins the nearest province
        out.append(p)
    if dropped:
        print(f"    outside the window, left out: {', '.join(sorted(set(dropped)))}")
    resolved = []
    for p in out:
        if isinstance(p, dict):
            resolved.append(p)
        elif p[0] == "merge":
            resolved.append(_merge(merged[p[1]], MERGE_A3[p[1]]))
        else:
            iso, key = p[1]
            group = grouped[p[1]]
            c = BY_ISO3[iso]
            if GROUPING[iso] == "country":
                spec = {"code": iso, "iso_3166_2": iso, "name": c["en"], "name_en": c["en"], "ko": c["short"], "type_en": "Country"}
            else:
                ko, en = GROUP_KO.get((iso, key), (None, key))
                if ko is None:
                    print(f"    ! no Korean name for {iso} region {key!r}")
                spec = {"code": f"{iso}-{_slug(key)}", "iso_3166_2": f"{iso}-{_slug(key)}", "name": key, "name_en": en,
                        "ko": ko or key, "type_en": "Region", "region": key}
            if len(group) == 1 and GROUPING[iso] != "country":
                spec.pop("code"), spec.pop("iso_3166_2")
            resolved.append(_merge(group, spec))
    out = resolved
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
