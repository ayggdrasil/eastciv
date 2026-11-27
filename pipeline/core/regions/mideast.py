"""The Middle East: Turkey, the Caucasus, Iran, Iraq, the Levant, the Arabian Peninsula and Egypt."""

ID = "mideast"
NAME = "중동"
EN = "Middle East"
SHORT = "중동"
GROUP_EN = "nineteen countries"
GROUP = "열아홉 나라"

# Colours are spread so that neighbours differ (tools: computed from the hex map's adjacency).
COUNTRIES = [
    {"iso3": "EGY", "name": "이집트 아랍 공화국", "short": "이집트", "en": "Egypt", "capital": "카이로", "color": "#d9ad3c", "emblem": "✦"},
    {"iso3": "IRN", "name": "이란 이슬람 공화국", "short": "이란", "en": "Iran", "capital": "테헤란", "color": "#3d6fc4", "emblem": "✸"},
    {"iso3": "TUR", "name": "튀르키예 공화국", "short": "튀르키예", "en": "Türkiye", "capital": "앙카라", "color": "#3f8f5a", "emblem": "☾"},
    {"iso3": "IRQ", "name": "이라크 공화국", "short": "이라크", "en": "Iraq", "capital": "바그다드", "color": "#2fa39a", "emblem": "★"},
    {"iso3": "SAU", "name": "사우디아라비아 왕국", "short": "사우디", "en": "Saudi Arabia", "capital": "리야드", "color": "#c8443a", "emblem": "✶"},
    {"iso3": "YEM", "name": "예멘 공화국", "short": "예멘", "en": "Yemen", "capital": "사나", "color": "#8a52b0", "emblem": "▲"},
    {"iso3": "SYR", "name": "시리아 아랍 공화국", "short": "시리아", "en": "Syria", "capital": "다마스쿠스", "color": "#c94a6a", "emblem": "★"},
    {"iso3": "JOR", "name": "요르단 하심 왕국", "short": "요르단", "en": "Jordan", "capital": "암만", "color": "#6fa8dc", "emblem": "✶"},
    {"iso3": "AZE", "name": "아제르바이잔 공화국", "short": "아제르바이잔", "en": "Azerbaijan", "capital": "바쿠", "color": "#9aa040", "emblem": "✸"},
    {"iso3": "ARE", "name": "아랍에미리트", "short": "UAE", "en": "United Arab Emirates", "capital": "아부다비", "color": "#9b6b4a", "emblem": "◆"},
    {"iso3": "ISR", "name": "이스라엘국", "short": "이스라엘", "en": "Israel", "capital": "예루살렘", "color": "#3d6fc4", "emblem": "✡"},
    {"iso3": "LBN", "name": "레바논 공화국", "short": "레바논", "en": "Lebanon", "capital": "베이루트", "color": "#8a52b0", "emblem": "▲"},
    {"iso3": "OMN", "name": "오만 술탄국", "short": "오만", "en": "Oman", "capital": "무스카트", "color": "#d9823b", "emblem": "✦"},
    {"iso3": "PSX", "name": "팔레스타인", "short": "팔레스타인", "en": "Palestine", "capital": "라말라", "color": "#d9823b", "emblem": "●"},
    {"iso3": "KWT", "name": "쿠웨이트국", "short": "쿠웨이트", "en": "Kuwait", "capital": "쿠웨이트시티", "color": "#9aa040", "emblem": "■"},
    {"iso3": "GEO", "name": "조지아", "short": "조지아", "en": "Georgia", "capital": "트빌리시", "color": "#e8dcc0", "emblem": "✚"},
    {"iso3": "ARM", "name": "아르메니아 공화국", "short": "아르메니아", "en": "Armenia", "capital": "예레반", "color": "#c8443a", "emblem": "✦"},
    {"iso3": "QAT", "name": "카타르국", "short": "카타르", "en": "Qatar", "capital": "도하", "color": "#3f8f5a", "emblem": "◆"},
    {"iso3": "BHR", "name": "바레인 왕국", "short": "바레인", "en": "Bahrain", "capital": "마나마", "color": "#d9ad3c", "emblem": "●"},
]
ADM0_ALIASES = {}
EXTRA_ECONOMIES = []
WB_CODES = {"PSX": "PSE"}  # the World Bank's "West Bank and Gaza"
IMF_CODES = {"PSX": "PSE"}
WIKIDATA_QIDS = {"PSX": "Q219060"}  # items in the West Bank and Gaza carry the State of Palestine as their country
# The UN buffer zone on the Golan and two small "neutral zones" between emirates: their land joins the neighbouring province.
EXCLUDE = {("SYR", "UNDOF"), ("ARE", "Neutral Zone")}

GROUPING = {"AZE": "region", "BHR": "country", "QAT": "country", "KWT": "country"}
GROUP_KO = {
    ("AZE", "Ganja-Gazakh Economic Region"): ("간자-가자흐 지역", "Ganja-Gazakh"),
    ("AZE", "Kalbajar-Lachin Economic Region"): ("켈베제르-라친 지역", "Kalbajar-Lachin"),
    ("AZE", "Naxçıvan Autonomous Republic"): ("나흐치반 자치 공화국", "Nakhchivan"),
    ("AZE", "Shaki-Zaqatala Economic Region"): ("셰키-자카탈라 지역", "Shaki-Zagatala"),
    ("AZE", "Guba-Khachmaz Economic Region"): ("구바-하치마스 지역", "Guba-Khachmaz"),
    ("AZE", "Aran Economic Region"): ("아란 지역", "Aran"),
    ("AZE", "Lankaran Economic Region"): ("렌케란 지역", "Lankaran"),
    ("AZE", "Yukhari Garabakh Economic Region"): ("상카라바흐 지역", "Upper Karabakh"),
    ("AZE", "Absheron Economic Region"): ("압셰론 지역", "Absheron"),
    ("AZE", "Daghlig Shirvan Economic Region"): ("산악 시르반 지역", "Mountainous Shirvan"),
}

ALBERS = {"lat1": 18.0, "lat2": 40.0, "lat0": 29.0, "lon0": 44.0}
PROJECTION_KO = "알베르스 정적 원추 도법(중앙 경선 동경 44°, 표준 위선 18°N·40°N)"
WRAP_WEST_OF = -180.0
PROVINCE_LON = (24.0, 64.0)
PROVINCE_LAT = (11.0, 44.5)
LON = (15.0, 72.0)
LAT = (5.0, 49.5)

HEX_KM = 20.0
MARGIN_KM = 180.0

RICE_COUNTRIES = set()
RICE_NOTE = ""
ENERGY_MIN = {"coal_plant": 1000, "gas_plant": 2000, "oil_plant": 1500}

TRADE_SOURCE = "imf"
TRADE_ZONES = [c["iso3"] for c in COUNTRIES]
TRADE_ZONE_NAME = {}
TRADE_NOTE = ("중동 열아홉 나라 사이의 {year}년 상품 교역(수출 + 수입, IMF 국제상품무역통계). 두 나라 가운데 큰 쪽의 신고값을 쓴다"
              "(자료를 내지 않은 나라는 상대국 신고값). 지도에는 10억 달러 이상인 쌍만 그린다. 품목별 자료는 없다.")
TRADE_MIN_USD = 1e9

CITY_NOTE = ("도시는 UN 세계도시화전망 2025의 '도시화 정도(Degree of Urbanisation)' 도시다. 행정 구역이 아니라 이어진 시가지 덩어리라서 "
             "'카이로'는 기자·쇼브라알헤이마를, '텔아비브'는 구시 단(Gush Dan) 대도시권을 포함한다.")
WIKIDATA_NOTE = "튀르키예·이스라엘·이란은 비교적 촘촘하고 예멘·이라크는 성기다"
WIKIDATA_CHUNK = {"museums": 5, "universities": 10}

PEDIA = [
    "국경은 Natural Earth의 기본(실효 지배) 경계를 따릅니다. 서안 지구와 가자 지구는 '팔레스타인'으로 따로 그렸고, 골란 고원 등 "
    "분쟁 지역은 Natural Earth의 선을 그대로 썼습니다. 예루살렘은 이스라엘이 정한 수도이나 국제적으로 널리 인정되지 않습니다. "
    "어느 쪽의 주장을 지지하는 것이 아닙니다.",
    "이집트는 아프리카 지도에도 들어 있습니다(같은 자료). 아제르바이잔의 78개 구는 10개 경제 지역으로, 바레인·카타르·쿠웨이트는 "
    "나라 전체를 한 지역으로 그렸습니다. 육각형 한 칸은 20 km 반지름입니다.",
]
FOREIGN_NOTE = "열아홉 나라 밖의 땅(그리스, 키프로스, 러시아 남부, 중앙아시아, 아프가니스탄, 파키스탄, 수단, 리비아, 에리트레아 등)"
