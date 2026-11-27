"""South Asia: the eight SAARC members (India, Pakistan, Bangladesh, Nepal, Bhutan, Sri Lanka, Maldives, Afghanistan)."""

ID = "southasia"
NAME = "남아시아"
EN = "South Asia"
SHORT = "남아시아"
GROUP_EN = "eight countries"
GROUP = "여덟 나라"

COUNTRIES = [
    {"iso3": "IND", "name": "인도 공화국", "short": "인도", "en": "India", "capital": "뉴델리", "color": "#d9823b", "emblem": "✸"},
    {"iso3": "PAK", "name": "파키스탄 이슬람 공화국", "short": "파키스탄", "en": "Pakistan", "capital": "이슬라마바드", "color": "#3f8f5a", "emblem": "☾"},
    {"iso3": "BGD", "name": "방글라데시 인민 공화국", "short": "방글라데시", "en": "Bangladesh", "capital": "다카", "color": "#c94a4a", "emblem": "●"},
    {"iso3": "AFG", "name": "아프가니스탄", "short": "아프가니스탄", "en": "Afghanistan", "capital": "카불", "color": "#9b7b5a", "emblem": "▲"},
    {"iso3": "NPL", "name": "네팔 연방 민주 공화국", "short": "네팔", "en": "Nepal", "capital": "카트만두", "color": "#3d6fc4", "emblem": "◆"},
    {"iso3": "LKA", "name": "스리랑카 민주 사회주의 공화국", "short": "스리랑카", "en": "Sri Lanka", "capital": "스리자야와르데네푸라코테", "color": "#8a52b0", "emblem": "✦"},
    {"iso3": "BTN", "name": "부탄 왕국", "short": "부탄", "en": "Bhutan", "capital": "팀부", "color": "#e0b84a", "emblem": "✶"},
    {"iso3": "MDV", "name": "몰디브 공화국", "short": "몰디브", "en": "Maldives", "capital": "말레", "color": "#2fa39a", "emblem": "★"},
]
ADM0_ALIASES = {}
EXTRA_ECONOMIES = []
EXCLUDE = set()

GROUPING = {"BTN": "country", "MDV": "country", "LKA": "region"}
GROUP_KO = {
    ("LKA", "Næ̆gĕnahira paḷāta"): ("동부주", "Eastern Province"),
    ("LKA", "Uturu paḷāta"): ("북부주", "Northern Province"),
    ("LKA", "Vayamba paḷāta"): ("북서부주", "North Western Province"),
    ("LKA", "Basnāhira paḷāta"): ("서부주", "Western Province"),
    ("LKA", "Dakuṇu paḷāta"): ("남부주", "Southern Province"),
    ("LKA", "Sabaragamuva paḷāta"): ("사바라가무와주", "Sabaragamuwa Province"),
    ("LKA", "Ūva paḷāta"): ("우바주", "Uva Province"),
    ("LKA", "Madhyama paḷāta"): ("중부주", "Central Province"),
    ("LKA", "Uturumæ̆da paḷāta"): ("북중부주", "North Central Province"),
}

ALBERS = {"lat1": 12.0, "lat2": 32.0, "lat0": 20.0, "lon0": 80.0}
PROJECTION_KO = "알베르스 정적 원추 도법(중앙 경선 동경 80°, 표준 위선 12°N·32°N)"
WRAP_WEST_OF = -180.0
# Provinces with their label point in this box belong to the map (overseas territories do not) ...
PROVINCE_LON = (58.0, 99.5)
PROVINCE_LAT = (-2.0, 39.5)
# ... and the data window covers the whole map rectangle (Albers fans out at the corners).
LON = (57.0, 102.0)
LAT = (-4.5, 41.0)

HEX_KM = 20.0
MARGIN_KM = 180.0

RICE_COUNTRIES = {"IND", "BGD", "LKA", "NPL"}
RICE_NOTE = "인도·방글라데시·스리랑카·네팔에서 관개 농지(ESA CCI 등급 20: 논이 많지만 인도 북부에서는 벼와 밀을 번갈아 심는 땅)"

COMTRADE_REPORTERS = ["IND", "PAK", "BGD", "AFG", "NPL", "LKA", "BTN", "MDV"]
TRADE_ZONES = [c["iso3"] for c in COUNTRIES]
TRADE_ZONE_NAME = {}
TRADE_NOTE = ("남아시아 여덟 나라 사이의 {year}년 상품 교역(수출 + 수입). 두 나라 가운데 큰 쪽의 신고값을 쓴다(자료를 내지 않은 나라는 "
              "상대국 신고값). 5천만 달러 이상인 쌍만 그린다.")
TRADE_MIN_USD = 5e7

CITY_NOTE = ("도시는 UN 세계도시화전망 2025의 '도시화 정도(Degree of Urbanisation)' 도시다. 행정 구역이 아니라 이어진 조밀한 정주지 "
             "덩어리라서 '뉴델리'는 구루그람·노이다 같은 둘레 도시를, '다카'는 나라양간지·가지푸르를 포함한다. 갠지스 평원과 케랄라처럼 "
             "농촌도 아주 조밀한 곳에서는 마을이 끊이지 않고 이어져, '하지푸르'(비하르, 약 990만 명)나 '코지코드'처럼 한 도시 이름을 단 "
             "거대한 덩어리가 생긴다: UN 자료 그대로다.")
WIKIDATA_NOTE = "인도 남부와 스리랑카는 비교적 촘촘하고 아프가니스탄·부탄은 성기다"

PEDIA = [
    "카슈미르는 Natural Earth의 기본(실효 지배) 경계를 따랐습니다: 인도가 관할하는 잠무 카슈미르·라다크는 인도, 아자드 카슈미르와 "
    "길기트발티스탄은 파키스탄, 악사이친은 중국(지도 밖 외국 땅)입니다. 어느 쪽의 영유권 주장을 지지하는 것이 아닙니다.",
    "스리랑카의 25개 구는 9개 주로 묶었고, 부탄과 몰디브는 나라 전체를 한 지역으로 그렸습니다. 네팔은 Natural Earth의 옛 14개 "
    "구역(zone)을 따랐습니다(2015년 이후 7개 주). 육각형 한 칸은 20 km 반지름입니다.",
]
FOREIGN_NOTE = "여덟 나라 밖의 땅(이란, 중앙아시아, 중국의 티베트·신장, 미얀마 등)"

# Power plants shown on the map (MW); the Northeast Asia map uses 3,000 MW coal and 1,500 MW gas.
ENERGY_MIN = {"coal_plant": 2000, "gas_plant": 1000}
