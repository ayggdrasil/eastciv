"""Africa: the 54 members of the African Union's continent (all UN members in Africa) and Western Sahara."""

ID = "africa"
NAME = "아프리카"
EN = "Africa"
SHORT = "아프리카"
GROUP_EN = "fifty-five countries and territories"
GROUP = "쉰다섯 나라와 지역"

# Colours: neighbours differ (assigned from the hex map's adjacency).
COUNTRIES = [
    {"iso3": "NGA", "name": "나이지리아 연방 공화국", "short": "나이지리아", "en": "Nigeria", "capital": "아부자", "color": "#c8443a", "emblem": "★"},
    {"iso3": "ETH", "name": "에티오피아 연방 민주 공화국", "short": "에티오피아", "en": "Ethiopia", "capital": "아디스아바바", "color": "#9aa040", "emblem": "✦"},
    {"iso3": "EGY", "name": "이집트 아랍 공화국", "short": "이집트", "en": "Egypt", "capital": "카이로", "color": "#e8dcc0", "emblem": "●"},
    {"iso3": "COD", "name": "콩고 민주 공화국", "short": "민주콩고", "en": "DR Congo", "capital": "킨샤사", "color": "#c8443a", "emblem": "◆"},
    {"iso3": "TZA", "name": "탄자니아 연합 공화국", "short": "탄자니아", "en": "Tanzania", "capital": "도도마", "color": "#3d6fc4", "emblem": "▲"},
    {"iso3": "ZAF", "name": "남아프리카 공화국", "short": "남아공", "en": "South Africa", "capital": "프리토리아", "color": "#c94a6a", "emblem": "■"},
    {"iso3": "KEN", "name": "케냐 공화국", "short": "케냐", "en": "Kenya", "capital": "나이로비", "color": "#6fa8dc", "emblem": "✸"},
    {"iso3": "UGA", "name": "우간다 공화국", "short": "우간다", "en": "Uganda", "capital": "캄팔라", "color": "#e8dcc0", "emblem": "✶"},
    {"iso3": "SDN", "name": "수단 공화국", "short": "수단", "en": "Sudan", "capital": "하르툼", "color": "#d9ad3c", "emblem": "✚"},
    {"iso3": "DZA", "name": "알제리 인민 민주 공화국", "short": "알제리", "en": "Algeria", "capital": "알제", "color": "#3d6fc4", "emblem": "☾"},
    {"iso3": "MAR", "name": "모로코 왕국", "short": "모로코", "en": "Morocco", "capital": "라바트", "color": "#c8443a", "emblem": "✿"},
    {"iso3": "AGO", "name": "앙골라 공화국", "short": "앙골라", "en": "Angola", "capital": "루안다", "color": "#d9823b", "emblem": "★"},
    {"iso3": "GHA", "name": "가나 공화국", "short": "가나", "en": "Ghana", "capital": "아크라", "color": "#9aa040", "emblem": "✦"},
    {"iso3": "MOZ", "name": "모잠비크 공화국", "short": "모잠비크", "en": "Mozambique", "capital": "마푸투", "color": "#3f8f5a", "emblem": "●"},
    {"iso3": "MDG", "name": "마다가스카르 공화국", "short": "마다가스카르", "en": "Madagascar", "capital": "안타나나리보", "color": "#d9823b", "emblem": "◆"},
    {"iso3": "CIV", "name": "코트디부아르 공화국", "short": "코트디부아르", "en": "Côte d'Ivoire", "capital": "야무수크로", "color": "#d9ad3c", "emblem": "▲"},
    {"iso3": "CMR", "name": "카메룬 공화국", "short": "카메룬", "en": "Cameroon", "capital": "야운데", "color": "#e8dcc0", "emblem": "■"},
    {"iso3": "NER", "name": "니제르 공화국", "short": "니제르", "en": "Niger", "capital": "니아메", "color": "#6fa8dc", "emblem": "✸"},
    {"iso3": "MLI", "name": "말리 공화국", "short": "말리", "en": "Mali", "capital": "바마코", "color": "#8a52b0", "emblem": "✶"},
    {"iso3": "BFA", "name": "부르키나파소", "short": "부르키나파소", "en": "Burkina Faso", "capital": "와가두구", "color": "#d9823b", "emblem": "✚"},
    {"iso3": "MWI", "name": "말라위 공화국", "short": "말라위", "en": "Malawi", "capital": "릴롱궤", "color": "#9aa040", "emblem": "☾"},
    {"iso3": "ZMB", "name": "잠비아 공화국", "short": "잠비아", "en": "Zambia", "capital": "루사카", "color": "#8a52b0", "emblem": "✿"},
    {"iso3": "TCD", "name": "차드 공화국", "short": "차드", "en": "Chad", "capital": "은자메나", "color": "#2fa39a", "emblem": "★"},
    {"iso3": "SOM", "name": "소말리아 연방 공화국", "short": "소말리아", "en": "Somalia", "capital": "모가디슈", "color": "#2fa39a", "emblem": "✦"},
    {"iso3": "SEN", "name": "세네갈 공화국", "short": "세네갈", "en": "Senegal", "capital": "다카르", "color": "#3f8f5a", "emblem": "●"},
    {"iso3": "ZWE", "name": "짐바브웨 공화국", "short": "짐바브웨", "en": "Zimbabwe", "capital": "하라레", "color": "#2fa39a", "emblem": "◆"},
    {"iso3": "GIN", "name": "기니 공화국", "short": "기니", "en": "Guinea", "capital": "코나크리", "color": "#c94a6a", "emblem": "▲"},
    {"iso3": "BEN", "name": "베냉 공화국", "short": "베냉", "en": "Benin", "capital": "포르토노보", "color": "#9b6b4a", "emblem": "■"},
    {"iso3": "RWA", "name": "르완다 공화국", "short": "르완다", "en": "Rwanda", "capital": "키갈리", "color": "#d9ad3c", "emblem": "✸"},
    {"iso3": "BDI", "name": "부룬디 공화국", "short": "부룬디", "en": "Burundi", "capital": "기테가", "color": "#2fa39a", "emblem": "✶"},
    {"iso3": "TUN", "name": "튀니지 공화국", "short": "튀니지", "en": "Tunisia", "capital": "튀니스", "color": "#d9823b", "emblem": "✚"},
    {"iso3": "SDS", "name": "남수단 공화국", "short": "남수단", "en": "South Sudan", "capital": "주바", "color": "#c94a6a", "emblem": "☾"},
    {"iso3": "TGO", "name": "토고 공화국", "short": "토고", "en": "Togo", "capital": "로메", "color": "#3d6fc4", "emblem": "✿"},
    {"iso3": "SLE", "name": "시에라리온 공화국", "short": "시에라리온", "en": "Sierra Leone", "capital": "프리타운", "color": "#c8443a", "emblem": "★"},
    {"iso3": "LBY", "name": "리비아", "short": "리비아", "en": "Libya", "capital": "트리폴리", "color": "#3f8f5a", "emblem": "✦"},
    {"iso3": "COG", "name": "콩고 공화국", "short": "콩고", "en": "Republic of the Congo", "capital": "브라자빌", "color": "#3f8f5a", "emblem": "●"},
    {"iso3": "CAF", "name": "중앙아프리카 공화국", "short": "중앙아프리카", "en": "Central African Republic", "capital": "방기", "color": "#9b6b4a", "emblem": "◆"},
    {"iso3": "LBR", "name": "라이베리아 공화국", "short": "라이베리아", "en": "Liberia", "capital": "몬로비아", "color": "#6fa8dc", "emblem": "▲"},
    {"iso3": "MRT", "name": "모리타니 이슬람 공화국", "short": "모리타니", "en": "Mauritania", "capital": "누악쇼트", "color": "#9b6b4a", "emblem": "■"},
    {"iso3": "ERI", "name": "에리트레아", "short": "에리트레아", "en": "Eritrea", "capital": "아스마라", "color": "#8a52b0", "emblem": "✸"},
    {"iso3": "NAM", "name": "나미비아 공화국", "short": "나미비아", "en": "Namibia", "capital": "빈트후크", "color": "#d9ad3c", "emblem": "✶"},
    {"iso3": "GMB", "name": "감비아 공화국", "short": "감비아", "en": "Gambia", "capital": "반줄", "color": "#c8443a", "emblem": "✚"},
    {"iso3": "BWA", "name": "보츠와나 공화국", "short": "보츠와나", "en": "Botswana", "capital": "가보로네", "color": "#9aa040", "emblem": "☾"},
    {"iso3": "GAB", "name": "가봉 공화국", "short": "가봉", "en": "Gabon", "capital": "리브르빌", "color": "#3d6fc4", "emblem": "✿"},
    {"iso3": "LSO", "name": "레소토 왕국", "short": "레소토", "en": "Lesotho", "capital": "마세루", "color": "#6fa8dc", "emblem": "★"},
    {"iso3": "GNB", "name": "기니비사우 공화국", "short": "기니비사우", "en": "Guinea-Bissau", "capital": "비사우", "color": "#2fa39a", "emblem": "✦"},
    {"iso3": "GNQ", "name": "적도 기니 공화국", "short": "적도기니", "en": "Equatorial Guinea", "capital": "말라보", "color": "#8a52b0", "emblem": "●"},
    {"iso3": "MUS", "name": "모리셔스 공화국", "short": "모리셔스", "en": "Mauritius", "capital": "포트루이스", "color": "#c94a6a", "emblem": "◆"},
    {"iso3": "SWZ", "name": "에스와티니 왕국", "short": "에스와티니", "en": "Eswatini", "capital": "음바바네", "color": "#e8dcc0", "emblem": "▲"},
    {"iso3": "DJI", "name": "지부티 공화국", "short": "지부티", "en": "Djibouti", "capital": "지부티", "color": "#9b6b4a", "emblem": "■"},
    {"iso3": "COM", "name": "코모로 연방", "short": "코모로", "en": "Comoros", "capital": "모로니", "color": "#3d6fc4", "emblem": "✸"},
    {"iso3": "CPV", "name": "카보베르데 공화국", "short": "카보베르데", "en": "Cabo Verde", "capital": "프라이아", "color": "#3f8f5a", "emblem": "✶"},
    {"iso3": "SAH", "name": "서사하라 (분쟁 지역)", "short": "서사하라", "en": "Western Sahara", "capital": "라윤", "color": "#d9ad3c", "emblem": "✚"},
    {"iso3": "STP", "name": "상투메 프린시페 민주 공화국", "short": "상투메프린시페", "en": "São Tomé and Príncipe", "capital": "상투메", "color": "#8a52b0", "emblem": "☾"},
    {"iso3": "SYC", "name": "세이셸 공화국", "short": "세이셸", "en": "Seychelles", "capital": "빅토리아", "color": "#d9823b", "emblem": "✿"},
]
# Somaliland declared independence in 1991 but is recognised by no UN member: drawn as part of Somalia.
ADM0_ALIASES = {"SOL": "SOM"}
EXTRA_ECONOMIES = []
WB_CODES = {"SDS": "SSD", "SAH": None}  # None: no World Bank figures (an invalid code breaks the whole request)
IMF_CODES = {"SDS": "SSD"}
# UN WUP, DOSE and the power-plant database write Western Sahara ESH and South Sudan SSD.
CODE_ALIASES = {"SSD": "SDS", "ESH": "SAH"}
# Western Sahara is a UN non-self-governing territory, drawn on its own: Natural Earth's strip east of the berm and
# Morocco's two regions west of it are merged into one "서사하라".
PROVINCE_COUNTRY = {("MAR", "Laâyoune - Boujdour - Sakia El Hamra"): "SAH", ("MAR", "Oued el Dahab"): "SAH"}
EXCLUDE = set()

GROUPING = {"UGA": "region", "MWI": "region", "BFA": "region", "GIN": "region",
            "CPV": "country", "MUS": "country", "SYC": "country", "BDI": "country", "LSO": "country", "SWZ": "country",
            "GMB": "country", "COM": "country", "STP": "country", "DJI": "country", "SAH": "country"}
# Malawi: three districts carry no region in Natural Earth (two in the north, one in the south).
GROUP_KEY = {"MWI": lambda p: p.get("region") or ("Southern" if (p.get("label") or [0, 0])[1] < -13.5 else "Northern")}
GROUP_KO = {
    ("UGA", "Western"): ("서부 지역", "Western Region"), ("UGA", "Central"): ("중부 지역", "Central Region"),
    ("UGA", "Eastern"): ("동부 지역", "Eastern Region"), ("UGA", "Northern"): ("북부 지역", "Northern Region"),
    ("MWI", "Northern"): ("북부 지역", "Northern Region"), ("MWI", "Central"): ("중부 지역", "Central Region"),
    ("MWI", "Southern"): ("남부 지역", "Southern Region"),
    ("BFA", "Est"): ("동부 지방", "Est"), ("BFA", "Cascades"): ("카스카드 지방", "Cascades"), ("BFA", "Sud-Ouest"): ("남서부 지방", "Sud-Ouest"),
    ("BFA", "Sahel"): ("사헬 지방", "Sahel"), ("BFA", "Nord"): ("북부 지방", "Nord"), ("BFA", "Boucle du Mouhoun"): ("무운 지방", "Boucle du Mouhoun"),
    ("BFA", "Hauts-Bassins"): ("오바생 지방", "Hauts-Bassins"), ("BFA", "Centre-Est"): ("중동부 지방", "Centre-Est"),
    ("BFA", "Centre-Sud"): ("중남부 지방", "Centre-Sud"), ("BFA", "Centre-Ouest"): ("중서부 지방", "Centre-Ouest"),
    ("BFA", "Plateau-Central"): ("중앙 고원 지방", "Plateau-Central"), ("BFA", "Centre"): ("중부 지방", "Centre"),
    ("BFA", "Centre-Nord"): ("중북부 지방", "Centre-Nord"),
    ("GIN", "Faranah"): ("파라나 지방", "Faranah"), ("GIN", "Kindia"): ("킨디아 지방", "Kindia"), ("GIN", "Mamou"): ("마무 지방", "Mamou"),
    ("GIN", "Nzérékoré"): ("은제레코레 지방", "Nzérékoré"), ("GIN", "Kankan"): ("캉칸 지방", "Kankan"), ("GIN", "Boke"): ("보케 지방", "Boké"),
    ("GIN", "Labé"): ("라베 지방", "Labé"), ("GIN", "Conakry"): ("코나크리", "Conakry"),
}

# Albers with standard parallels either side of the equator (19°S and 21°N): a near-cylindrical equal-area map.
ALBERS = {"lat1": -19.0, "lat2": 21.0, "lat0": 0.0, "lon0": 18.0}
PROJECTION_KO = "알베르스 정적 원추 도법(중앙 경선 동경 18°, 표준 위선 19°S·21°N)"
WRAP_WEST_OF = -180.0
PROVINCE_LON = (-26.0, 58.5)
PROVINCE_LAT = (-36.0, 38.5)
LON = (-35.0, 67.0)
LAT = (-44.0, 44.5)

HEX_KM = 30.0
MARGIN_KM = 200.0

RICE_COUNTRIES = {"MDG"}
RICE_NOTE = "마다가스카르에서 관개 농지(ESA CCI 등급 20: 마다가스카르 고원에서는 대부분 논)"
ENERGY_MIN = {"coal_plant": 1000, "gas_plant": 1000, "oil_plant": 500}

TRADE_SOURCE = "imf"
TRADE_ZONES = [c["iso3"] for c in COUNTRIES if c["iso3"] != "SAH"]  # no trade statistics for Western Sahara
TRADE_ZONE_NAME = {}
TRADE_NOTE = ("아프리카 나라 사이의 {year}년 상품 교역(수출 + 수입, IMF 국제상품무역통계). 두 나라 가운데 큰 쪽의 신고값을 쓴다"
              "(자료를 내지 않은 나라는 상대국 신고값). 지도에는 5억 달러 이상인 쌍만 그린다. 아프리카 안의 교역은 나라들의 "
              "전체 교역에 비해 작고, 비공식 국경 무역은 통계에 잡히지 않는다. 품목별 자료는 없다.")
TRADE_MIN_USD = 5e8

CITY_NOTE = ("도시는 UN 세계도시화전망 2025의 '도시화 정도(Degree of Urbanisation)' 도시다. 행정 구역이 아니라 이어진 시가지 덩어리라서 "
             "'라고스'는 이케자·이코로두 등을, '카이로'는 기자를 포함한다. 나이지리아 남동부나 나일 삼각주처럼 농촌도 조밀한 곳에서는 "
             "작은 도시 이름을 단 큰 덩어리가 생긴다: UN 자료 그대로다.")
WIKIDATA_NOTE = "남아공·이집트·모로코·나이지리아는 비교적 촘촘하고 사헬과 중앙아프리카는 성기다"
WIKIDATA_CHUNK = {"museums": 10, "universities": 15, "places": 20, "mines": 20, "military": 20, "heritage": 20}

PEDIA = [
    "국경은 Natural Earth의 기본(실효 지배) 경계를 따릅니다. 서사하라는 UN의 비자치 지역으로 따로 그렸고(모로코 행정구역 가운데 "
    "그 안의 두 지방도 서사하라로 그렸습니다), 소말릴란드는 소말리아의 일부로 그렸습니다. 어느 쪽의 주장을 지지하는 것이 아닙니다.",
    "이집트는 중동 지도에도 들어 있습니다. 우간다(112개 구 → 4개 지역)·말라위·부르키나파소·기니는 상위 지역으로 묶었고, 작은 나라와 "
    "섬나라(부룬디, 레소토, 에스와티니, 감비아, 지부티, 코모로, 카보베르데, 상투메프린시페, 모리셔스, 세이셸)는 나라 전체를 한 "
    "지역으로 그렸습니다. 육각형 한 칸은 30 km 반지름입니다(대륙이 커서 동북아와 같은 크기).",
]
FOREIGN_NOTE = "아프리카 밖의 땅(유럽 남부, 중동, 아라비아반도)과 프랑스령 레위니옹·마요트, 스페인령 카나리아 제도 등"

