"""The world on one map: every UN member state, Taiwan, Kosovo, Palestine and Western Sahara, plus the larger dependent
territories (Greenland, Puerto Rico, New Caledonia ...). Antarctica is left out.

The regional maps' country entries, naming fixes and groupings are reused (imported from their profiles), so a country
reads the same on every map. Only big countries are split into provinces here: at 50 km hexes a province of a small
country would be a single hex, so smaller countries are drawn whole.
"""

from . import africa, europe, mideast, neasia, seasia, southasia

ID = "world"
NAME = "세계"
EN = "World"
SHORT = "세계"
GROUP_EN = "countries of the world"
GROUP = "세계의 나라와 지역"

_EMBLEMS = ["★", "✦", "●", "◆", "▲", "■", "✸", "✶", "✚", "☾", "✿"]


def _new(rows):
    return [{"iso3": i, "name": n, "short": s, "en": e, "capital": c, "color": "#9b6b4a", "emblem": _EMBLEMS[k % len(_EMBLEMS)]}
            for k, (i, n, s, e, c) in enumerate(rows)]


_TAIWAN = _new([("TWN", "중화민국(대만)", "대만", "Taiwan", "타이베이")])
_CENTRAL_ASIA = _new([
    ("KAZ", "카자흐스탄 공화국", "카자흐스탄", "Kazakhstan", "아스타나"),
    ("UZB", "우즈베키스탄 공화국", "우즈베키스탄", "Uzbekistan", "타슈켄트"),
    ("TKM", "투르크메니스탄", "투르크메니스탄", "Turkmenistan", "아시가바트"),
    ("KGZ", "키르기스 공화국", "키르기스스탄", "Kyrgyzstan", "비슈케크"),
    ("TJK", "타지키스탄 공화국", "타지키스탄", "Tajikistan", "두샨베"),
])
_NORTH_AMERICA = _new([
    ("USA", "미합중국", "미국", "United States", "워싱턴 D.C."),
    ("CAN", "캐나다", "캐나다", "Canada", "오타와"),
    ("MEX", "멕시코 합중국", "멕시코", "Mexico", "멕시코시티"),
    ("GRL", "그린란드 (덴마크 자치령)", "그린란드", "Greenland", "누크"),
])
_CARIBBEAN = _new([
    ("GTM", "과테말라 공화국", "과테말라", "Guatemala", "과테말라시티"),
    ("HND", "온두라스 공화국", "온두라스", "Honduras", "테구시갈파"),
    ("SLV", "엘살바도르 공화국", "엘살바도르", "El Salvador", "산살바도르"),
    ("NIC", "니카라과 공화국", "니카라과", "Nicaragua", "마나과"),
    ("CRI", "코스타리카 공화국", "코스타리카", "Costa Rica", "산호세"),
    ("PAN", "파나마 공화국", "파나마", "Panama", "파나마시티"),
    ("BLZ", "벨리즈", "벨리즈", "Belize", "벨모판"),
    ("CUB", "쿠바 공화국", "쿠바", "Cuba", "아바나"),
    ("HTI", "아이티 공화국", "아이티", "Haiti", "포르토프랭스"),
    ("DOM", "도미니카 공화국", "도미니카공화국", "Dominican Republic", "산토도밍고"),
    ("JAM", "자메이카", "자메이카", "Jamaica", "킹스턴"),
    ("PRI", "푸에르토리코 (미국 자치령)", "푸에르토리코", "Puerto Rico", "산후안"),
    ("TTO", "트리니다드 토바고 공화국", "트리니다드토바고", "Trinidad and Tobago", "포트오브스페인"),
    ("BHS", "바하마 연방", "바하마", "The Bahamas", "나소"),
    ("BRB", "바베이도스", "바베이도스", "Barbados", "브리지타운"),
    ("LCA", "세인트루시아", "세인트루시아", "Saint Lucia", "캐스트리스"),
    ("VCT", "세인트빈센트 그레나딘", "세인트빈센트", "Saint Vincent and the Grenadines", "킹스타운"),
    ("GRD", "그레나다", "그레나다", "Grenada", "세인트조지스"),
    ("ATG", "앤티가 바부다", "앤티가바부다", "Antigua and Barbuda", "세인트존스"),
    ("DMA", "도미니카 연방", "도미니카연방", "Dominica", "로조"),
    ("KNA", "세인트키츠 네비스 연방", "세인트키츠네비스", "Saint Kitts and Nevis", "바스테르"),
])
_SOUTH_AMERICA = _new([
    ("BRA", "브라질 연방 공화국", "브라질", "Brazil", "브라질리아"),
    ("COL", "콜롬비아 공화국", "콜롬비아", "Colombia", "보고타"),
    ("ARG", "아르헨티나 공화국", "아르헨티나", "Argentina", "부에노스아이레스"),
    ("PER", "페루 공화국", "페루", "Peru", "리마"),
    ("VEN", "베네수엘라 볼리바르 공화국", "베네수엘라", "Venezuela", "카라카스"),
    ("CHL", "칠레 공화국", "칠레", "Chile", "산티아고"),
    ("ECU", "에콰도르 공화국", "에콰도르", "Ecuador", "키토"),
    ("BOL", "볼리비아 다민족국", "볼리비아", "Bolivia", "수크레"),
    ("PRY", "파라과이 공화국", "파라과이", "Paraguay", "아순시온"),
    ("URY", "우루과이 동방 공화국", "우루과이", "Uruguay", "몬테비데오"),
    ("GUY", "가이아나 협동 공화국", "가이아나", "Guyana", "조지타운"),
    ("SUR", "수리남 공화국", "수리남", "Suriname", "파라마리보"),
    ("FLK", "포클랜드 제도 (영국령, 아르헨티나와 분쟁)", "포클랜드", "Falkland Islands", "스탠리"),
])
_OCEANIA = _new([
    ("AUS", "오스트레일리아 연방", "호주", "Australia", "캔버라"),
    ("PNG", "파푸아뉴기니 독립국", "파푸아뉴기니", "Papua New Guinea", "포트모르즈비"),
    ("NZL", "뉴질랜드", "뉴질랜드", "New Zealand", "웰링턴"),
    ("FJI", "피지 공화국", "피지", "Fiji", "수바"),
    ("SLB", "솔로몬 제도", "솔로몬제도", "Solomon Islands", "호니아라"),
    ("VUT", "바누아투 공화국", "바누아투", "Vanuatu", "포트빌라"),
    ("NCL", "누벨칼레도니 (프랑스령)", "누벨칼레도니", "New Caledonia", "누메아"),
    ("PYF", "프랑스령 폴리네시아", "폴리네시아", "French Polynesia", "파페에테"),
    ("WSM", "사모아 독립국", "사모아", "Samoa", "아피아"),
    ("KIR", "키리바시 공화국", "키리바시", "Kiribati", "타라와"),
    ("FSM", "미크로네시아 연방", "미크로네시아", "Micronesia", "팔리키르"),
    ("TON", "통가 왕국", "통가", "Tonga", "누쿠알로파"),
    ("MHL", "마셜 제도 공화국", "마셜제도", "Marshall Islands", "마주로"),
    ("PLW", "팔라우 공화국", "팔라우", "Palau", "응게룰무드"),
    ("NRU", "나우루 공화국", "나우루", "Nauru", "야렌"),
    ("TUV", "투발루", "투발루", "Tuvalu", "푸나푸티"),
    ("GUM", "괌 (미국령)", "괌", "Guam", "하갓냐"),
])
_EUROPE_EXTRA = _new([("FRO", "페로 제도 (덴마크 자치령)", "페로제도", "Faroe Islands", "토르스하운")])

# Neighbour-aware colours (tools/assign_colors.py world), applied over the regional maps' colours.
COLORS = {
    "KOR": "#9aa040", "PRK": "#9b6b4a", "CHN": "#d9ad3c", "JPN": "#9aa040", "RUS": "#c8443a", "MNG": "#c94a6a", "TWN": "#c8443a", "IDN": "#3f8f5a", "PHL": "#9aa040",
    "VNM": "#9b6b4a", "THA": "#3d6fc4", "MMR": "#3f8f5a", "MYS": "#d9ad3c", "KHM": "#8a52b0", "LAO": "#e8dcc0", "SGP": "#2fa39a", "TLS": "#3d6fc4", "BRN": "#d9823b",
    "IND": "#d9823b", "PAK": "#9aa040", "BGD": "#9b6b4a", "AFG": "#8a52b0", "NPL": "#8a52b0", "LKA": "#6fa8dc", "BTN": "#c94a6a", "MDV": "#d9ad3c", "KAZ": "#6fa8dc",
    "UZB": "#d9823b", "TKM": "#e8dcc0", "KGZ": "#2fa39a", "TJK": "#3d6fc4", "EGY": "#d9823b", "IRN": "#2fa39a", "TUR": "#9b6b4a", "IRQ": "#c8443a", "SAU": "#3d6fc4",
    "YEM": "#c94a6a", "SYR": "#d9ad3c", "JOR": "#e8dcc0", "AZE": "#c94a6a", "ARE": "#9aa040", "ISR": "#3f8f5a", "LBN": "#c94a6a", "OMN": "#6fa8dc", "PSX": "#6fa8dc",
    "KWT": "#8a52b0", "GEO": "#9aa040", "ARM": "#3d6fc4", "QAT": "#2fa39a", "BHR": "#9b6b4a", "DEU": "#2fa39a", "GBR": "#2fa39a", "FRA": "#9aa040", "ITA": "#c94a6a",
    "ESP": "#d9ad3c", "POL": "#e8dcc0", "UKR": "#9b6b4a", "ROU": "#d9823b", "NLD": "#3f8f5a", "BEL": "#6fa8dc", "CZE": "#d9ad3c", "SWE": "#3f8f5a", "PRT": "#8a52b0",
    "GRC": "#6fa8dc", "HUN": "#3d6fc4", "BLR": "#3f8f5a", "AUT": "#c8443a", "CHE": "#d9823b", "SRB": "#e8dcc0", "BGR": "#c94a6a", "DNK": "#8a52b0", "FIN": "#d9823b",
    "NOR": "#3d6fc4", "SVK": "#6fa8dc", "IRL": "#c8443a", "HRV": "#3f8f5a", "BIH": "#d9ad3c", "MDA": "#9aa040", "ALB": "#2fa39a", "LTU": "#8a52b0", "SVN": "#9b6b4a",
    "MKD": "#c8443a", "LVA": "#2fa39a", "KOS": "#8a52b0", "EST": "#9b6b4a", "CYP": "#9aa040", "MNE": "#9aa040", "LUX": "#3d6fc4", "MLT": "#e8dcc0", "ISL": "#c8443a",
    "FRO": "#c8443a", "NGA": "#c94a6a", "ETH": "#3f8f5a", "COD": "#9b6b4a", "TZA": "#8a52b0", "ZAF": "#e8dcc0", "KEN": "#c8443a", "UGA": "#d9823b", "SDN": "#d9ad3c",
    "DZA": "#9aa040", "MAR": "#6fa8dc", "AGO": "#9aa040", "GHA": "#6fa8dc", "MOZ": "#3d6fc4", "MDG": "#6fa8dc", "CIV": "#8a52b0", "CMR": "#2fa39a", "NER": "#c8443a",
    "MLI": "#9b6b4a", "BFA": "#d9ad3c", "MWI": "#2fa39a", "ZMB": "#d9ad3c", "TCD": "#6fa8dc", "SOM": "#2fa39a", "SEN": "#3d6fc4", "ZWE": "#3f8f5a", "GIN": "#c94a6a",
    "BEN": "#d9823b", "RWA": "#3f8f5a", "BDI": "#6fa8dc", "TUN": "#c94a6a", "SDS": "#c94a6a", "TGO": "#3d6fc4", "SLE": "#d9823b", "LBY": "#8a52b0", "COG": "#3d6fc4",
    "CAF": "#e8dcc0", "LBR": "#3f8f5a", "MRT": "#2fa39a", "ERI": "#9aa040", "NAM": "#c8443a", "GMB": "#d9ad3c", "BWA": "#d9823b", "GAB": "#c8443a", "LSO": "#d9ad3c",
    "GNB": "#e8dcc0", "GNQ": "#9b6b4a", "MUS": "#3f8f5a", "SWZ": "#c94a6a", "DJI": "#8a52b0", "COM": "#2fa39a", "CPV": "#d9823b", "SAH": "#3f8f5a", "STP": "#c94a6a",
    "SYC": "#6fa8dc", "USA": "#3f8f5a", "CAN": "#3d6fc4", "MEX": "#c8443a", "GRL": "#e8dcc0", "GTM": "#2fa39a", "HND": "#6fa8dc", "SLV": "#d9823b", "NIC": "#d9ad3c",
    "CRI": "#d9823b", "PAN": "#9b6b4a", "BLZ": "#c94a6a", "CUB": "#9b6b4a", "HTI": "#3d6fc4", "DOM": "#e8dcc0", "JAM": "#e8dcc0", "PRI": "#9aa040", "TTO": "#9b6b4a",
    "BHS": "#e8dcc0", "BRB": "#c8443a", "LCA": "#3f8f5a", "VCT": "#3d6fc4", "GRD": "#d9ad3c", "ATG": "#9b6b4a", "DMA": "#c8443a", "KNA": "#8a52b0", "BRA": "#8a52b0",
    "COL": "#3d6fc4", "ARG": "#c94a6a", "PER": "#d9823b", "VEN": "#6fa8dc", "CHL": "#e8dcc0", "ECU": "#9aa040", "BOL": "#d9ad3c", "PRY": "#9b6b4a", "URY": "#3f8f5a",
    "GUY": "#c8443a", "SUR": "#e8dcc0", "FLK": "#2fa39a", "AUS": "#2fa39a", "PNG": "#8a52b0", "NZL": "#8a52b0", "FJI": "#d9ad3c", "SLB": "#c8443a", "VUT": "#d9823b",
    "NCL": "#c94a6a", "PYF": "#6fa8dc", "WSM": "#9aa040", "KIR": "#e8dcc0", "FSM": "#3d6fc4", "TON": "#d9ad3c", "MHL": "#3f8f5a", "PLW": "#8a52b0", "NRU": "#2fa39a",
    "TUV": "#d9823b", "GUM": "#c94a6a",
}


def _countries():
    out, seen = [], set()
    blocks = [neasia.COUNTRIES, _TAIWAN, seasia.COUNTRIES, southasia.COUNTRIES, _CENTRAL_ASIA, mideast.COUNTRIES,
              europe.COUNTRIES, _EUROPE_EXTRA, africa.COUNTRIES, _NORTH_AMERICA, _CARIBBEAN, _SOUTH_AMERICA, _OCEANIA]
    for block in blocks:
        for c in block:
            if c["iso3"] not in seen:  # Egypt is on both the Middle East and the Africa maps
                seen.add(c["iso3"])
                out.append({**c, "color": COLORS.get(c["iso3"], c["color"])})
    return out


COUNTRIES = _countries()
_ISO = {c["iso3"] for c in COUNTRIES}
_PROFILES = [neasia, seasia, southasia, mideast, europe, africa]


def _merged(name):
    out = {}
    for p in _PROFILES:
        out.update(getattr(p, name, {}))
    return out


# Hong Kong and Macau are China's (as on the Northeast Asia map), Åland Finland's, Somaliland Somalia's. Northern
# Cyprus (recognised only by Turkey) and the UN buffer zone are drawn as Cyprus, and the Baikonur lease as Kazakhstan.
ADM0_ALIASES = {**_merged("ADM0_ALIASES"), "CYN": "CYP", "CNM": "CYP", "KAB": "KAZ"}
EXTRA_ECONOMIES = ["HKG", "MAC"]
WB_CODES = {**_merged("WB_CODES"), "TWN": None, "FLK": None}  # no World Bank figures for Taiwan or the Falklands
IMF_CODES = _merged("IMF_CODES")
CODE_ALIASES = _merged("CODE_ALIASES")
WIKIDATA_QIDS = _merged("WIKIDATA_QIDS")
PROVINCE_COUNTRY = {k: v for k, v in _merged("PROVINCE_COUNTRY").items() if v in _ISO}
EXCLUDE = europe.EXCLUDE | mideast.EXCLUDE  # Ceuta, Melilla, Mount Athos; the Golan UNDOF zone, the old Neutral Zone
MERGE_A3 = _merged("MERGE_A3")
KO_SUFFIX = {**_merged("KO_SUFFIX"), "KAZ": "주", "UZB": "주"}

# Countries drawn with provinces: about 40 hexes (260,000 km²) or more, or 40 million people or more. Where admin-1
# units would be smaller than a few hexes they are grouped into regions (France's régions, Japan's eight regions ...).
_PROVINCES = {
    "RUS", "CAN", "USA", "CHN", "BRA", "AUS", "IND", "ARG", "KAZ", "COD", "DZA", "MEX", "SAU", "IDN", "SDN", "LBY", "IRN",
    "MNG", "PER", "TCD", "MLI", "AGO", "ZAF", "NER", "COL", "ETH", "BOL", "MRT", "EGY", "TZA", "VEN", "NGA", "PAK", "NAM",
    "MOZ", "TUR", "ZMB", "CHL", "MMR", "AFG", "SOM", "FRA", "SDS", "CAF", "MDG", "MAR", "KEN", "BWA", "UKR", "THA", "ESP",
    "TKM", "PNG", "CMR", "YEM", "UZB", "SWE", "IRQ", "PRY", "ZWE", "NOR", "JPN", "DEU", "COG", "MYS", "CIV", "POL", "OMN",
    "ITA", "PHL", "BFA", "GAB", "VNM", "GBR", "UGA", "BGD",
}
_REGIONAL_GROUPING = _merged("GROUPING")
GROUPING = {c["iso3"]: "country" for c in COUNTRIES if c["iso3"] not in _PROVINCES}
GROUPING.update({iso: "region" for iso in _PROVINCES if _REGIONAL_GROUPING.get(iso) == "region"})
GROUPING.update({"JPN": "region", "THA": "region", "VNM": "region", "TUR": "region"})

# Turkey's seven geographical regions (coğrafi bölgeler), by Natural Earth's province names.
_TUR = {
    "Marmara": ["Edirne", "Kirklareli", "Tekirdag", "Istanbul", "Kocaeli", "Yalova", "Sakarya", "Bilecik", "Bursa",
                "Balikesir", "Çanakkale"],
    "Aegean": ["Izmir", "Manisa", "Aydin", "Denizli", "Mugla", "Afyonkarahisar", "Kütahya", "Usak"],
    "Mediterranean": ["Antalya", "Isparta", "Burdur", "Mersin", "Adana", "Hatay", "Osmaniye", "K. Maras"],
    "Central Anatolia": ["Ankara", "Konya", "Karaman", "Aksaray", "Nigde", "Nevsehir", "Kirsehir", "Kinkkale", "Çankiri",
                         "Eskisehir", "Kayseri", "Sivas", "Yozgat"],
    "Black Sea": ["Düzce", "Bolu", "Zinguldak", "Bartın", "Karabük", "Kastamonu", "Sinop", "Çorum", "Amasya", "Samsun",
                  "Tokat", "Ordu", "Giresun", "Gümüshane", "Trabzon", "Bayburt", "Rize", "Artvin"],
    "Eastern Anatolia": ["Erzurum", "Erzincan", "Kars", "Ardahan", "Iğdir", "Agri", "Malatya", "Elazig", "Tunceli", "Bingöl",
                         "Mus", "Bitlis", "Van", "Hakkari"],
    "Southeastern Anatolia": ["Gaziantep", "Kilis", "Adiyaman", "Sanliurfa", "Diyarbakir", "Mardin", "Batman", "Siirt", "Sirnak"],
}
_TUR_OF = {name: reg for reg, names in _TUR.items() for name in names}
# Vietnam's eight regions: Natural Earth's region field, corrected where it disagrees with the official grouping
# (Hanoi is in the Red River Delta, Kon Tum and Gia Lai in the Central Highlands ...) or is missing.
_VNM_FIX = {"Ha Noi": "Đồng Bằng Sông Hồng", "Kon Tum": "Tây Nguyên", "Gia Lai": "Tây Nguyên", "Bình Thuận": "Nam Trung Bộ",
            "Ninh Thuận": "Nam Trung Bộ", "Quàng Nam": "Nam Trung Bộ", "Hau Giang": "đồng bằng sông Cửu Long",
            "Can Tho": "đồng bằng sông Cửu Long", "Thái Nguyên": "Đông Bắc", "Lào Cai": "Tây Bắc", "Lai Chau": "Tây Bắc",
            "Yên Bái": "Tây Bắc"}
GROUP_KEY = {
    **{k: v for k, v in _merged("GROUP_KEY").items() if GROUPING.get(k) == "region"},
    "TUR": lambda p: _TUR_OF.get(p.get("name")),
    "VNM": lambda p: _VNM_FIX.get(p.get("name")) or p.get("region") or p.get("name"),
    "JPN": lambda p: p.get("region") or "Kyushu",  # Saga and Nagasaki carry no region in Natural Earth
}
GROUP_KO = {k: v for k, v in _merged("GROUP_KO").items() if GROUPING.get(k[0]) == "region"}
GROUP_KO.update({
    ("FRA", "Guyane française"): ("프랑스령 기아나", "French Guiana"), ("FRA", "Martinique"): ("마르티니크", "Martinique"),
    ("FRA", "Guadeloupe"): ("과들루프", "Guadeloupe"), ("FRA", "Réunion"): ("레위니옹", "Réunion"), ("FRA", "Mayotte"): ("마요트", "Mayotte"),
    ("ESP", "Canary Is."): ("카나리아 제도", "Canary Islands"),
    ("JPN", "Hokkaido"): ("홋카이도", "Hokkaidō"), ("JPN", "Tohoku"): ("도호쿠 지방", "Tōhoku"), ("JPN", "Kanto"): ("간토 지방", "Kantō"),
    ("JPN", "Chubu"): ("주부 지방", "Chūbu"), ("JPN", "Kinki"): ("긴키 지방", "Kinki"), ("JPN", "Chugoku"): ("주고쿠 지방", "Chūgoku"),
    ("JPN", "Shikoku"): ("시코쿠 지방", "Shikoku"), ("JPN", "Kyushu"): ("규슈 지방", "Kyūshū"), ("JPN", "Okinawa"): ("오키나와", "Okinawa"),
    ("THA", "Northern"): ("북부 지방", "Northern Thailand"), ("THA", "Northeastern"): ("동북부(이산)", "Isan"),
    ("THA", "Central"): ("중부 지방", "Central Thailand"), ("THA", "Eastern"): ("동부 지방", "Eastern Thailand"),
    ("THA", "Western"): ("서부 지방", "Western Thailand"), ("THA", "Southern"): ("남부 지방", "Southern Thailand"),
    ("VNM", "Tây Bắc"): ("서북부", "Northwest"), ("VNM", "Đông Bắc"): ("동북부", "Northeast"),
    ("VNM", "Đồng Bằng Sông Hồng"): ("홍강 삼각주", "Red River Delta"), ("VNM", "Bắc Trung Bộ"): ("북중부", "North Central Coast"),
    ("VNM", "Nam Trung Bộ"): ("남중부 해안", "South Central Coast"), ("VNM", "Tây Nguyên"): ("중부 고원", "Central Highlands"),
    ("VNM", "Đông Nam Bộ"): ("동남부", "Southeast"), ("VNM", "đồng bằng sông Cửu Long"): ("메콩강 삼각주", "Mekong Delta"),
    ("TUR", "Marmara"): ("마르마라 지방", "Marmara Region"), ("TUR", "Aegean"): ("에게 지방", "Aegean Region"),
    ("TUR", "Mediterranean"): ("지중해 지방", "Mediterranean Region"), ("TUR", "Central Anatolia"): ("중앙아나톨리아 지방", "Central Anatolia"),
    ("TUR", "Black Sea"): ("흑해 지방", "Black Sea Region"), ("TUR", "Eastern Anatolia"): ("동아나톨리아 지방", "Eastern Anatolia"),
    ("TUR", "Southeastern Anatolia"): ("남동아나톨리아 지방", "Southeastern Anatolia"),
})

# Equal Earth (equal-area) centred on 11°E: the cut at 169°W runs through the Bering Strait, so all of Russia (Chukotka
# included) stays on the east and Alaska on the west. The western Aleutians and the Pacific islands west of 169°W
# (Fiji, Tonga, Samoa) appear on the east edge.
ALBERS = None
EQUAL_EARTH = {"lon0": 11.0}
PROJECTION_KO = "이퀄 어스 도법(Equal Earth: 넓이가 정확한 세계 지도, 중앙 경선 동경 11°)"
WRAP_WEST_OF = -169.0
LON = (-169.0, 191.0)
LAT = (-60.0, 85.0)

HEX_KM = 50.0
MARGIN_KM = 300.0

RICE_COUNTRIES = neasia.RICE_COUNTRIES | seasia.RICE_COUNTRIES | southasia.RICE_COUNTRIES | africa.RICE_COUNTRIES | {"TWN"}
RICE_NOTE = "동아시아·동남아시아·남아시아와 마다가스카르에서 관개 농지(ESA CCI 등급 20: 이 지역들에서는 대부분 논)"
ENERGY_MIN = {"coal_plant": 2000, "gas_plant": 2000, "oil_plant": 1500, "hydro": 1500, "wind": 600, "solar": 500}

# Total goods trade between the world's biggest economies (and Hong Kong), IMF IMTS. Taiwan publishes no IMF figures:
# its pairs come from its partners' reports.
TRADE_SOURCE = "imf"
TRADE_ZONES = ["USA", "CHN", "HKG", "JPN", "DEU", "IND", "GBR", "FRA", "ITA", "CAN", "BRA", "RUS", "KOR", "AUS", "MEX",
               "ESP", "IDN", "NLD", "SAU", "TUR", "CHE", "TWN", "POL", "BEL", "SWE", "ARG", "IRL", "THA", "AUT", "NOR",
               "ARE", "SGP", "VNM", "MYS", "PHL", "BGD", "ISR", "DNK", "ZAF", "EGY", "NGA", "CHL", "COL", "PAK", "CZE",
               "QAT", "KAZ", "IRQ", "IRN", "PER"]
TRADE_ZONE_NAME = {"HKG": "홍콩"}
TRADE_NOTE = ("세계 50대 경제(와 홍콩) 사이의 {year}년 상품 교역(수출 + 수입, IMF 국제상품무역통계). 두 나라 가운데 큰 쪽의 신고값을 쓴다"
              "(대만·이란처럼 IMF에 자료를 내지 않는 나라는 상대국 신고값). 지도에는 300억 달러 이상인 쌍만 그린다. 품목별 자료는 없다.")
TRADE_MIN_USD = 3e10

CITY_NOTE = ("도시는 UN 세계도시화전망 2025의 '도시화 정도(Degree of Urbanisation)' 도시다. 행정 구역이 아니라 이어진 시가지 덩어리라서 "
             "'서울'은 인천과 경기도 대부분을, '도쿄'는 요코하마를, '뉴욕'은 뉴저지 북부를 포함한다.")
CITY_MIN_POP = 500_000  # 50 km hexes: 200,000-people towns would crowd the map
WIKIDATA_NOTE = "유럽·북미·일본·러시아는 촘촘하고 아프리카와 중앙아시아는 성기다"
WIKIDATA_CHUNK = {"museums": 8, "universities": 12, "places": 12, "mines": 20, "military": 15, "heritage": 25}
QUAKE_PERIODS = [(y, min(y + 3, 2026)) for y in range(1976, 2026, 3)]  # 20,000 rows per request: three years at a time
ETOPO_STRIDE = 10

PEDIA = [
    "UN 회원국 193개 나라와 대만·코소보·팔레스타인·서사하라, 그리고 그린란드·푸에르토리코·누벨칼레도니 같은 큰 해외 영토를 한 지도에 "
    "그렸습니다. 국경은 Natural Earth의 기본(실효 지배) 경계를 따르되, 승인한 UN 회원국이 없거나 하나뿐인 소말릴란드와 북키프로스는 "
    "소말리아와 키프로스의 일부로 그렸습니다. 크림반도는 우크라이나로 그렸습니다(UN 총회 결의 68/262). 어느 쪽의 주장을 지지하는 것이 아닙니다.",
    "육각형 한 칸은 50 km 반지름(약 6,500 km²)입니다. 그래서 넓이 26만 km² 이상이거나 인구 4천만 이상인 나라만 주·도 단위로 나누고"
    "(프랑스·이탈리아·스페인·영국·일본·태국·베트남·튀르키예·필리핀 등은 상위 지역으로 묶음), 나머지는 나라 전체를 한 지역으로 그렸습니다. "
    "한국처럼 작은 나라의 지방은 지역 지도(동북아시아 등)에서 볼 수 있습니다.",
    "모나코·바티칸·산마리노·리히텐슈타인·안도라 같은 초소형 국가와 작은 해외 영토는 육각형보다 훨씬 작아 넣지 않았고, 남극도 뺐습니다. "
    "세계은행은 대만의 통계를 내지 않아 대만의 인구·경제는 격자 자료(GHSL, Kummu 외)로만 셉니다.",
]
FOREIGN_NOTE = "남극, 초소형 국가(모나코·바티칸 등)와 지도에 넣지 않은 작은 해외 영토"
