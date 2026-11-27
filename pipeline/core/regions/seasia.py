"""Southeast Asia: the ten ASEAN members and Timor-Leste."""

ID = "seasia"
NAME = "동남아시아"
EN = "Southeast Asia"
SHORT = "동남아"
GROUP_EN = "eleven countries"
GROUP = "열한 나라"

COUNTRIES = [
    {"iso3": "IDN", "name": "인도네시아 공화국", "short": "인도네시아", "en": "Indonesia", "capital": "자카르타", "color": "#c96a2b", "emblem": "✦"},
    {"iso3": "PHL", "name": "필리핀 공화국", "short": "필리핀", "en": "Philippines", "capital": "마닐라", "color": "#4a9fd8", "emblem": "★"},
    {"iso3": "VNM", "name": "베트남 사회주의 공화국", "short": "베트남", "en": "Vietnam", "capital": "하노이", "color": "#d0453a", "emblem": "★"},
    {"iso3": "THA", "name": "타이 왕국", "short": "태국", "en": "Thailand", "capital": "방콕", "color": "#8a52b0", "emblem": "◆"},
    {"iso3": "MMR", "name": "미얀마 연방 공화국", "short": "미얀마", "en": "Myanmar", "capital": "네피도", "color": "#d9ad3c", "emblem": "✶"},
    {"iso3": "MYS", "name": "말레이시아", "short": "말레이시아", "en": "Malaysia", "capital": "쿠알라룸푸르", "color": "#2fa39a", "emblem": "✸"},
    {"iso3": "KHM", "name": "캄보디아 왕국", "short": "캄보디아", "en": "Cambodia", "capital": "프놈펜", "color": "#3d6fc4", "emblem": "▲"},
    {"iso3": "LAO", "name": "라오 인민 민주 공화국", "short": "라오스", "en": "Laos", "capital": "비엔티안", "color": "#3f8f5a", "emblem": "●"},
    {"iso3": "SGP", "name": "싱가포르 공화국", "short": "싱가포르", "en": "Singapore", "capital": "싱가포르", "color": "#e07a9a", "emblem": "✚"},
    {"iso3": "TLS", "name": "동티모르 민주 공화국", "short": "동티모르", "en": "Timor-Leste", "capital": "딜리", "color": "#b9b3a6", "emblem": "■"},
    {"iso3": "BRN", "name": "브루나이 다루살람", "short": "브루나이", "en": "Brunei", "capital": "반다르스리브가완", "color": "#e8d48a", "emblem": "☾"},
]
ADM0_ALIASES = {}
EXTRA_ECONOMIES = []
EXCLUDE = set()

# Whole countries merged into one province (smaller than a few hexes, or split into many tiny units), and countries
# whose provinces are merged into Natural Earth's "region" field (the Philippines' 118 provinces → 17 regions).
GROUPING = {"SGP": "country", "BRN": "country", "TLS": "country", "PHL": "region"}
GROUP_KO = {
    ("PHL", "Autonomous Region in Muslim Mindanao (ARMM)"): ("방사모로", "Bangsamoro"),
    ("PHL", "Davao (Region XI)"): ("다바오 지방", "Davao Region"),
    ("PHL", "Zamboanga Peninsula (Region IX)"): ("삼보앙가반도 지방", "Zamboanga Peninsula"),
    ("PHL", "MIMAROPA (Region IV-B)"): ("미마로파", "Mimaropa"),
    ("PHL", "Dinagat Islands (Region XIII)"): ("카라가 지방", "Caraga"),
    ("PHL", "Northern Mindanao (Region X)"): ("북민다나오 지방", "Northern Mindanao"),
    ("PHL", "SOCCSKSARGEN (Region XII)"): ("속사르젠", "Soccsksargen"),
    ("PHL", "Eastern Visayas (Region VIII)"): ("동비사야 지방", "Eastern Visayas"),
    ("PHL", "Central Luzon (Region III)"): ("중부 루손 지방", "Central Luzon"),
    ("PHL", "CALABARZON (Region IV-A)"): ("칼라바르손", "Calabarzon"),
    ("PHL", "Bicol (Region V)"): ("비콜 지방", "Bicol Region"),
    ("PHL", "National Capital Region"): ("마닐라 수도권", "Metro Manila"),
    ("PHL", "Ilocos (Region I)"): ("일로코스 지방", "Ilocos Region"),
    ("PHL", "Cagayan Valley (Region II)"): ("카가얀밸리 지방", "Cagayan Valley"),
    ("PHL", "Central Visayas (Region VII)"): ("중부 비사야 지방", "Central Visayas"),
    ("PHL", "Western Visayas (Region VI)"): ("서비사야 지방", "Western Visayas"),
    ("PHL", "Cordillera Administrative Region (CAR)"): ("코르디예라 행정구", "Cordillera"),
}

# Albers equal-area conic centred on 117°E; the region straddles the equator (10°S-28°N).
ALBERS = {"lat1": -2.0, "lat2": 22.0, "lat0": 10.0, "lon0": 117.0}
PROJECTION_KO = "알베르스 정적 원추 도법(중앙 경선 동경 117°, 표준 위선 2°S·22°N)"
WRAP_WEST_OF = -180.0
# Provinces with their label point in this box belong to the map (overseas territories do not) ...
PROVINCE_LON = (91.0, 142.5)
PROVINCE_LAT = (-12.5, 29.5)
# ... and the data window covers the whole map rectangle (Albers fans out at the corners).
LON = (89.0, 147.0)
LAT = (-15.0, 31.5)

HEX_KM = 20.0
MARGIN_KM = 180.0

RICE_COUNTRIES = {"IDN", "PHL", "VNM", "THA", "MMR", "MYS", "KHM", "LAO", "TLS"}
RICE_NOTE = "동남아 여러 나라에서 관개 농지(ESA CCI 등급 20: 이 지역에서는 대부분 논)"

COMTRADE_REPORTERS = ["IDN", "PHL", "VNM", "THA", "MMR", "MYS", "KHM", "LAO", "SGP", "TLS", "BRN"]
TRADE_ZONES = [c["iso3"] for c in COUNTRIES]
TRADE_ZONE_NAME = {}
TRADE_NOTE = ("동남아 열한 나라 사이의 {year}년 상품 교역(수출 + 수입). 두 나라 가운데 큰 쪽의 신고값을 쓴다(자료를 내지 않은 나라는 "
              "상대국 신고값). 3억 달러 이상인 쌍만 그린다.")
TRADE_MIN_USD = 3e8

CITY_NOTE = ("도시는 UN 세계도시화전망 2025의 '도시화 정도(Degree of Urbanisation)' 도시다. 행정 구역이 아니라 이어진 시가지 덩어리라서 "
             "'자카르타'는 브카시·데폭·탕그랑 같은 둘레 도시를, '마닐라'는 케손시티 등 수도권 전체를 포함한다.")
WIKIDATA_NOTE = "싱가포르·말레이시아·태국은 비교적 촘촘하고 미얀마·라오스·동티모르는 성기다"

PEDIA = [
    "필리핀의 118개 주는 17개 지방(region)으로 묶었고, 싱가포르·브루나이·동티모르는 나라 전체를 한 지역으로 그렸습니다. "
    "육각형 한 칸은 20 km 반지름입니다(동북아 지도는 30 km).",
    "인도네시아와 베트남의 행정구역은 Natural Earth v5.1.2의 경계(인도네시아 33개 주, 베트남 63개 성)를 따랐습니다. "
    "이후 새로 생긴 주나 2025년 베트남의 성 통합은 반영되지 않았습니다.",
]
FOREIGN_NOTE = "열한 나라 밖의 땅(중국 남부, 인도의 안다만 제도, 방글라데시, 파푸아뉴기니, 오스트레일리아 북부 등)"

# Power plants shown on the map (MW); the Northeast Asia map uses 3,000 MW coal and 1,500 MW gas.
ENERGY_MIN = {"coal_plant": 1500, "gas_plant": 1000}
