"""Northeast Asia: South Korea, North Korea, China, Japan, Russia and Mongolia (the original eastciv map)."""

ID = "neasia"
NAME = "동북아시아"
EN = "Northeast Asia"
SHORT = "동북아"
GROUP_EN = "six countries"
GROUP = "여섯 나라"

# Order = the order countries are listed in the UI. iso3 codes as in Natural Earth (ADM0_A3) and the World Bank.
COUNTRIES = [
    {"iso3": "KOR", "name": "대한민국", "short": "한국", "en": "South Korea", "capital": "서울", "color": "#3d6fc4", "emblem": "☯"},
    {"iso3": "PRK", "name": "조선민주주의인민공화국", "short": "북한", "en": "North Korea", "capital": "평양", "color": "#8a52b0", "emblem": "★"},
    {"iso3": "CHN", "name": "중화인민공화국", "short": "중국", "en": "China", "capital": "베이징", "color": "#d0453a", "emblem": "✦"},
    {"iso3": "JPN", "name": "일본", "short": "일본", "en": "Japan", "capital": "도쿄", "color": "#ece3d2", "emblem": "●"},
    {"iso3": "RUS", "name": "러시아 연방", "short": "러시아", "en": "Russia", "capital": "모스크바", "color": "#d9ad3c", "emblem": "✚"},
    {"iso3": "MNG", "name": "몽골", "short": "몽골", "en": "Mongolia", "capital": "울란바토르", "color": "#2fa39a", "emblem": "◆"},
]

# Natural Earth files Hong Kong and Macau as their own map units; both are Special Administrative Regions of China,
# so their admin-1 units are listed under China (as the UN statistics do).
ADM0_ALIASES = {"HKG": "CHN", "MAC": "CHN"}
# Extra World Bank / Comtrade / Kummu economies folded into a member (their own national figures exist).
EXTRA_ECONOMIES = ["HKG", "MAC"]

# Crimea and Sevastopol: Natural Earth's admin-1 files them under Russia, its admin-0 draws them in Ukraine. They are
# left out (drawn as Ukraine's foreign land), matching UN General Assembly resolution 68/262.
EXCLUDE = {("RUS", "Crimea"), ("RUS", "Sevastopol")}
FOREIGN_PROVINCES = EXCLUDE

# Projection: Albers equal-area conic centred on 105°E (central China, the middle of Russia's span from
# Kaliningrad at 20°E to Chukotka at 170°W), standard parallels 25°N and 65°N.
ALBERS = {"lat1": 25.0, "lat2": 65.0, "lat0": 45.0, "lon0": 105.0}
PROJECTION_KO = "알베르스 정적 원추 도법(중앙 경선 동경 105°, 표준 위선 25°N·65°N)"
# Longitudes west of this are wrapped east (+360) so Chukotka (east of 180°) stays next to the rest of Russia.
WRAP_WEST_OF = -100.0
# lon/lat window that sources clip to (wrapped longitudes, so 190 = 170°W).
LON = (15.0, 195.0)
LAT = (10.0, 83.0)

HEX_KM = 30.0
MARGIN_KM = 200.0

# Irrigated cropland reads as paddy rice here.
RICE_COUNTRIES = {"CHN", "JPN", "KOR", "PRK"}
RICE_NOTE = "한국·북한·중국·일본에서 관개 농지(ESA CCI 등급 20: 동아시아에서는 대부분 논)"

# UN Comtrade: who reports (Russia stopped publishing detailed trade in 2022; North Korea never has) and the zones.
COMTRADE_REPORTERS = ["KOR", "CHN", "JPN", "MNG", "HKG"]
TRADE_ZONES = ["KOR", "PRK", "CHN", "HKG", "JPN", "RUS", "MNG"]
TRADE_ZONE_NAME = {"HKG": "홍콩"}
TRADE_NOTE = ("여섯 나라와 홍콩 사이의 {year}년 상품 교역(수출 + 수입). 두 나라 가운데 큰 쪽의 신고값을 쓴다(러시아·북한은 자료를 내지 않아 "
              "상대국 신고값). 3억 달러 이상인 쌍만 그린다. 남북 교역은 국제 교역 통계에 없다.")
TRADE_MIN_USD = 3e8

CITY_NOTE = ("도시는 UN 세계도시화전망 2025의 '도시화 정도(Degree of Urbanisation)' 도시다. 행정 구역이 아니라 이어진 시가지 덩어리라서 "
             "'서울'은 인천과 경기도 대부분을, '광저우'는 포산을 포함한다.")
WIKIDATA_NOTE = "러시아·일본은 촘촘하고 중국·북한은 성기다"

# Shown in the Almanac ("지도는 어떻게 만들었나").
PEDIA = [
    "크림반도는 Natural Earth의 국가 경계와 UN 총회 결의 68/262에 따라 러시아에 넣지 않았습니다. 대만은 요청한 여섯 나라에 "
    "들지 않아 외국 땅으로 그렸습니다.",
    "서울·부산·홍콩·마카오처럼 육각형보다 작은 지역은 그 지역 픽셀을 가장 많이 담은 육각형 하나를 받습니다. "
    "홍콩의 18개 구는 하나의 특별행정구로 합쳤습니다.",
]
FOREIGN_NOTE = "여섯 나라 밖의 땅(카자흐스탄, 우크라이나, 핀란드, 인도, 동남아시아, 대만, 알래스카 등)"

# Hong Kong's 18 districts become one Special Administrative Region; Macau's units one too.
MERGE_A3 = {
    "HKG": {"code": "CN-HK", "iso_3166_2": "CN-HK", "name": "Hong Kong", "name_en": "Hong Kong", "ko": "홍콩",
            "type_en": "Special Administrative Region", "label": [114.17, 22.32]},
    "MAC": {"iso_3166_2": "CN-MO", "name": "Macau", "name_en": "Macau", "ko": "마카오", "type_en": "Special Administrative Region"},
}
WIKIDATA_AS_OF = "2026-11-26"
# The first map's raw files predate the multi-region layout: they sit at the top of each source folder, and its land
# cover tiles were cropped to its latitudes.
LEGACY_RAW = True
