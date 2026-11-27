"""Europe: the 27 EU members, the UK, Norway, Switzerland, Iceland, Ukraine, Belarus, Moldova and the western Balkans.

Russia and Turkey are left out (Russia is on the Northeast Asia map); they, the Caucasus and North Africa are drawn as
foreign land around the edges.
"""

ID = "europe"
NAME = "유럽"
EN = "Europe"
SHORT = "유럽"
GROUP_EN = "forty countries"
GROUP = "마흔 나라"

_R1, _R2, _R3, _R4, _R5, _R6, _R7 = "#c8443a", "#d4524a", "#b8483e", "#dc5a5a", "#c0392b", "#a83232", "#e06666"
COUNTRIES = [
    {"iso3": "DEU", "name": "독일 연방 공화국", "short": "독일", "en": "Germany", "capital": "베를린", "color": "#8a52b0", "emblem": "✚"},
    {"iso3": "GBR", "name": "그레이트브리튼 북아일랜드 연합왕국", "short": "영국", "en": "United Kingdom", "capital": "런던", "color": _R1, "emblem": "✶"},
    {"iso3": "FRA", "name": "프랑스 공화국", "short": "프랑스", "en": "France", "capital": "파리", "color": "#3d6fc4", "emblem": "✿"},
    {"iso3": "ITA", "name": "이탈리아 공화국", "short": "이탈리아", "en": "Italy", "capital": "로마", "color": "#3f8f5a", "emblem": "★"},
    {"iso3": "ESP", "name": "스페인 왕국", "short": "스페인", "en": "Spain", "capital": "마드리드", "color": "#d9ad3c", "emblem": "✦"},
    {"iso3": "POL", "name": "폴란드 공화국", "short": "폴란드", "en": "Poland", "capital": "바르샤바", "color": _R4, "emblem": "▲"},
    {"iso3": "UKR", "name": "우크라이나", "short": "우크라이나", "en": "Ukraine", "capital": "키이우", "color": "#4a7fd0", "emblem": "✸"},
    {"iso3": "ROU", "name": "루마니아", "short": "루마니아", "en": "Romania", "capital": "부쿠레슈티", "color": "#d9ad3c", "emblem": "◆"},
    {"iso3": "NLD", "name": "네덜란드 왕국", "short": "네덜란드", "en": "Netherlands", "capital": "암스테르담", "color": "#d9823b", "emblem": "●"},
    {"iso3": "BEL", "name": "벨기에 왕국", "short": "벨기에", "en": "Belgium", "capital": "브뤼셀", "color": "#8e3b5a", "emblem": "■"},
    {"iso3": "CZE", "name": "체코 공화국", "short": "체코", "en": "Czechia", "capital": "프라하", "color": "#3d6fc4", "emblem": "◆"},
    {"iso3": "SWE", "name": "스웨덴 왕국", "short": "스웨덴", "en": "Sweden", "capital": "스톡홀름", "color": "#d9ad3c", "emblem": "✚"},
    {"iso3": "PRT", "name": "포르투갈 공화국", "short": "포르투갈", "en": "Portugal", "capital": "리스본", "color": "#9aa040", "emblem": "●"},
    {"iso3": "GRC", "name": "그리스 공화국", "short": "그리스", "en": "Greece", "capital": "아테네", "color": "#6fa8dc", "emblem": "✚"},
    {"iso3": "HUN", "name": "헝가리", "short": "헝가리", "en": "Hungary", "capital": "부다페스트", "color": "#9aa040", "emblem": "✦"},
    {"iso3": "BLR", "name": "벨라루스 공화국", "short": "벨라루스", "en": "Belarus", "capital": "민스크", "color": "#3f8f5a", "emblem": "◆"},
    {"iso3": "AUT", "name": "오스트리아 공화국", "short": "오스트리아", "en": "Austria", "capital": "빈", "color": "#2fa39a", "emblem": "■"},
    {"iso3": "CHE", "name": "스위스 연방", "short": "스위스", "en": "Switzerland", "capital": "베른", "color": _R2, "emblem": "✚"},
    {"iso3": "SRB", "name": "세르비아 공화국", "short": "세르비아", "en": "Serbia", "capital": "베오그라드", "color": "#3d6fc4", "emblem": "✶"},
    {"iso3": "BGR", "name": "불가리아 공화국", "short": "불가리아", "en": "Bulgaria", "capital": "소피아", "color": "#3f8f5a", "emblem": "▲"},
    {"iso3": "DNK", "name": "덴마크 왕국", "short": "덴마크", "en": "Denmark", "capital": "코펜하겐", "color": "#8e3b5a", "emblem": "✚"},
    {"iso3": "FIN", "name": "핀란드 공화국", "short": "핀란드", "en": "Finland", "capital": "헬싱키", "color": "#6fa8dc", "emblem": "✚"},
    {"iso3": "NOR", "name": "노르웨이 왕국", "short": "노르웨이", "en": "Norway", "capital": "오슬로", "color": _R3, "emblem": "✚"},
    {"iso3": "SVK", "name": "슬로바키아 공화국", "short": "슬로바키아", "en": "Slovakia", "capital": "브라티슬라바", "color": "#d9823b", "emblem": "✚"},
    {"iso3": "IRL", "name": "아일랜드", "short": "아일랜드", "en": "Ireland", "capital": "더블린", "color": "#3f8f5a", "emblem": "✿"},
    {"iso3": "HRV", "name": "크로아티아 공화국", "short": "크로아티아", "en": "Croatia", "capital": "자그레브", "color": _R5, "emblem": "■"},
    {"iso3": "BIH", "name": "보스니아 헤르체고비나", "short": "보스니아", "en": "Bosnia and Herzegovina", "capital": "사라예보", "color": "#d9ad3c", "emblem": "▲"},
    {"iso3": "MDA", "name": "몰도바 공화국", "short": "몰도바", "en": "Moldova", "capital": "키시너우", "color": "#8a52b0", "emblem": "●"},
    {"iso3": "ALB", "name": "알바니아 공화국", "short": "알바니아", "en": "Albania", "capital": "티라나", "color": _R6, "emblem": "✶"},
    {"iso3": "LTU", "name": "리투아니아 공화국", "short": "리투아니아", "en": "Lithuania", "capital": "빌뉴스", "color": "#d9ad3c", "emblem": "●"},
    {"iso3": "SVN", "name": "슬로베니아 공화국", "short": "슬로베니아", "en": "Slovenia", "capital": "류블랴나", "color": "#6fa8dc", "emblem": "▲"},
    {"iso3": "MKD", "name": "북마케도니아 공화국", "short": "북마케도니아", "en": "North Macedonia", "capital": "스코페", "color": "#d9ad3c", "emblem": "✸"},
    {"iso3": "LVA", "name": "라트비아 공화국", "short": "라트비아", "en": "Latvia", "capital": "리가", "color": "#8e3b5a", "emblem": "★"},
    {"iso3": "KOS", "name": "코소보 공화국", "short": "코소보", "en": "Kosovo", "capital": "프리슈티나", "color": "#d77fa1", "emblem": "★"},
    {"iso3": "EST", "name": "에스토니아 공화국", "short": "에스토니아", "en": "Estonia", "capital": "탈린", "color": "#3d6fc4", "emblem": "■"},
    {"iso3": "CYP", "name": "키프로스 공화국", "short": "키프로스", "en": "Cyprus", "capital": "니코시아", "color": "#d9823b", "emblem": "✿"},
    {"iso3": "MNE", "name": "몬테네그로", "short": "몬테네그로", "en": "Montenegro", "capital": "포드고리차", "color": "#2fa39a", "emblem": "✦"},
    {"iso3": "LUX", "name": "룩셈부르크 대공국", "short": "룩셈부르크", "en": "Luxembourg", "capital": "룩셈부르크", "color": "#d77fa1", "emblem": "◆"},
    {"iso3": "MLT", "name": "몰타 공화국", "short": "몰타", "en": "Malta", "capital": "발레타", "color": _R7, "emblem": "✚"},
    {"iso3": "ISL", "name": "아이슬란드", "short": "아이슬란드", "en": "Iceland", "capital": "레이캬비크", "color": "#3d6fc4", "emblem": "✚"},
]
# Åland is part of Finland (Natural Earth maps it as its own unit).
ADM0_ALIASES = {"ALD": "FIN"}
EXTRA_ECONOMIES = []
# The World Bank codes Kosovo XKX (Natural Earth: KOS).
WB_CODES = {"KOS": "XKX"}

# Crimea and Sevastopol: Natural Earth's admin-1 files them under Russia, its admin-0 draws them in Ukraine. They are
# Ukraine's here (UN General Assembly resolution 68/262), as the Northeast Asia map leaves them out of Russia.
PROVINCE_COUNTRY = {("RUS", "Crimea"): "UKR", ("RUS", "Sevastopol"): "UKR"}
# Ceuta and Melilla lie in Africa; Mount Athos is a monastic enclave far smaller than a hex (its land joins the
# neighbouring Greek region).
EXCLUDE = {("ESP", "Ceuta"), ("ESP", "Melilla"), ("GRC", "Ayion Oros")}
# Natural Earth units merged into one province (an aliased map unit → one province).
MERGE_A3 = {"ALD": {"code": "FI-01", "name": "Åland", "name_en": "Åland Islands", "ko": "올란드 제도", "type_en": "Autonomous Region"}}

GROUPING = {"FRA": "region", "GBR": "region", "ITA": "region", "ESP": "region", "IRL": "region", "HUN": "region", "BIH": "region",
            "LVA": "region", "SVN": "country", "MLT": "country", "MKD": "country", "MDA": "country", "LUX": "country",
            "MNE": "country", "KOS": "country"}
# England by region, Scotland / Wales / Northern Ireland whole.
GROUP_KEY = {"GBR": lambda p: p.get("geonunit") if p.get("geonunit") != "England" else p.get("region")}
GROUP_KO = {
    ("FRA", "Hauts-de-France"): ("오드프랑스", "Hauts-de-France"), ("FRA", "Grand Est"): ("그랑테스트", "Grand Est"),
    ("FRA", "Provence-Alpes-Côte-d'Azur"): ("프로방스알프코트다쥐르", "Provence-Alpes-Côte d'Azur"),
    ("FRA", "Auvergne-Rhône-Alpes"): ("오베르뉴론알프", "Auvergne-Rhône-Alpes"), ("FRA", "Nouvelle-Aquitaine"): ("누벨아키텐", "Nouvelle-Aquitaine"),
    ("FRA", "Occitanie"): ("옥시타니", "Occitania"), ("FRA", "Bourgogne-Franche-Comté"): ("부르고뉴프랑슈콩테", "Bourgogne-Franche-Comté"),
    ("FRA", "Pays de la Loire"): ("페이드라루아르", "Pays de la Loire"), ("FRA", "Bretagne"): ("브르타뉴", "Brittany"),
    ("FRA", "Normandie"): ("노르망디", "Normandy"), ("FRA", "Corse"): ("코르스", "Corsica"),
    ("FRA", "Centre-Val de Loire"): ("상트르발드루아르", "Centre-Val de Loire"), ("FRA", "Île-de-France"): ("일드프랑스", "Île-de-France"),
    ("ITA", "Valle d'Aosta"): ("발레다오스타", "Aosta Valley"), ("ITA", "Piemonte"): ("피에몬테", "Piedmont"),
    ("ITA", "Lombardia"): ("롬바르디아", "Lombardy"), ("ITA", "Trentino-Alto Adige"): ("트렌티노알토아디제", "Trentino-South Tyrol"),
    ("ITA", "Liguria"): ("리구리아", "Liguria"), ("ITA", "Emilia-Romagna"): ("에밀리아로마냐", "Emilia-Romagna"),
    ("ITA", "Marche"): ("마르케", "Marche"), ("ITA", "Veneto"): ("베네토", "Veneto"),
    ("ITA", "Friuli-Venezia Giulia"): ("프리울리베네치아줄리아", "Friuli-Venezia Giulia"), ("ITA", "Abruzzo"): ("아브루초", "Abruzzo"),
    ("ITA", "Molise"): ("몰리세", "Molise"), ("ITA", "Apulia"): ("풀리아", "Apulia"), ("ITA", "Basilicata"): ("바실리카타", "Basilicata"),
    ("ITA", "Calabria"): ("칼라브리아", "Calabria"), ("ITA", "Campania"): ("캄파니아", "Campania"), ("ITA", "Lazio"): ("라치오", "Lazio"),
    ("ITA", "Toscana"): ("토스카나", "Tuscany"), ("ITA", "Sicily"): ("시칠리아", "Sicily"), ("ITA", "Sardegna"): ("사르데냐", "Sardinia"),
    ("ITA", "Umbria"): ("움브리아", "Umbria"),
    ("ESP", "Foral de Navarra"): ("나바라", "Navarre"), ("ESP", "País Vasco"): ("바스크", "Basque Country"),
    ("ESP", "Aragón"): ("아라곤", "Aragon"), ("ESP", "Cataluña"): ("카탈루냐", "Catalonia"),
    ("ESP", "Extremadura"): ("에스트레마두라", "Extremadura"), ("ESP", "Andalucía"): ("안달루시아", "Andalusia"),
    ("ESP", "Galicia"): ("갈리시아", "Galicia"), ("ESP", "Castilla y León"): ("카스티야이레온", "Castile and León"),
    ("ESP", "Valenciana"): ("발렌시아", "Valencian Community"), ("ESP", "Murcia"): ("무르시아", "Region of Murcia"),
    ("ESP", "Asturias"): ("아스투리아스", "Asturias"), ("ESP", "Cantabria"): ("칸타브리아", "Cantabria"),
    ("ESP", "Islas Baleares"): ("발레아레스 제도", "Balearic Islands"), ("ESP", "La Rioja"): ("라리오하", "La Rioja"),
    ("ESP", "Castilla-La Mancha"): ("카스티야라만차", "Castilla-La Mancha"), ("ESP", "Madrid"): ("마드리드", "Community of Madrid"),
    ("GBR", "North East"): ("북동잉글랜드", "North East England"), ("GBR", "North West"): ("북서잉글랜드", "North West England"),
    ("GBR", "Yorkshire and the Humber"): ("요크셔험버", "Yorkshire and the Humber"), ("GBR", "East Midlands"): ("이스트미들랜즈", "East Midlands"),
    ("GBR", "West Midlands"): ("웨스트미들랜즈", "West Midlands"), ("GBR", "East"): ("동잉글랜드", "East of England"),
    ("GBR", "Greater London"): ("런던", "Greater London"), ("GBR", "South East"): ("남동잉글랜드", "South East England"),
    ("GBR", "South West"): ("남서잉글랜드", "South West England"), ("GBR", "Scotland"): ("스코틀랜드", "Scotland"),
    ("GBR", "Wales"): ("웨일스", "Wales"), ("GBR", "Northern Ireland"): ("북아일랜드", "Northern Ireland"),
    ("IRL", "Border"): ("보더 지역", "Border"), ("IRL", "Dublin"): ("더블린", "Dublin"), ("IRL", "Mid-East"): ("미드이스트 지역", "Mid-East"),
    ("IRL", "South-East"): ("남동부 지역", "South-East"), ("IRL", "South-West"): ("남서부 지역", "South-West"),
    ("IRL", "Mid-West"): ("미드웨스트 지역", "Mid-West"), ("IRL", "West"): ("서부 지역", "West"), ("IRL", "Midlands"): ("미들랜즈 지역", "Midlands"),
    ("HUN", "Northern Great Plain"): ("북대평원", "Northern Great Plain"), ("HUN", "Great Southern Plain"): ("남대평원", "Southern Great Plain"),
    ("HUN", "Western Transdanubia"): ("서트란스다누비아", "Western Transdanubia"), ("HUN", "Southern Transdanubia"): ("남트란스다누비아", "Southern Transdanubia"),
    ("HUN", "Northern Hungary"): ("북헝가리", "Northern Hungary"), ("HUN", "Central Transdanubia"): ("중부 트란스다누비아", "Central Transdanubia"),
    ("HUN", "Central Hungary"): ("중부 헝가리", "Central Hungary"),
    ("BIH", "Federacija Bosna i Hercegovina"): ("보스니아 헤르체고비나 연방", "Federation of Bosnia and Herzegovina"),
    ("BIH", "Repuplika Srpska"): ("스릅스카 공화국", "Republika Srpska"),
    ("LVA", "Vidzeme"): ("비제메", "Vidzeme"), ("LVA", "Riga"): ("리가", "Riga"), ("LVA", "Latgale"): ("라트갈레", "Latgale"),
    ("LVA", "Zemgale"): ("젬갈레", "Zemgale"), ("LVA", "Kurzeme"): ("쿠르제메", "Courland"),
}
# Korean suffix for oblasts (as Russian regions get 주 on the Northeast Asia map).
KO_SUFFIX = {"UKR": "주", "BLR": "주"}

ALBERS = {"lat1": 40.0, "lat2": 64.0, "lat0": 52.0, "lon0": 15.0}
PROJECTION_KO = "알베르스 정적 원추 도법(중앙 경선 동경 15°, 표준 위선 40°N·64°N)"
WRAP_WEST_OF = -180.0
# Provinces with their label point in this box belong to the map (overseas territories do not) ...
PROVINCE_LON = (-25.5, 46.0)
PROVINCE_LAT = (33.5, 72.0)
# ... and the data window covers the whole map rectangle (Albers fans out at the corners).
LON = (-40.0, 65.0)
LAT = (30.0, 74.5)

HEX_KM = 20.0
MARGIN_KM = 160.0

RICE_COUNTRIES = set()
RICE_NOTE = ""

COMTRADE_REPORTERS = [c["iso3"] for c in COUNTRIES if c["iso3"] != "KOS"]
TRADE_ZONES = [c["iso3"] for c in COUNTRIES]
TRADE_ZONE_NAME = {}
TRADE_NOTE = ("유럽 마흔 나라 사이의 {year}년 상품 교역(수출 + 수입, IMF 국제상품무역통계). 두 나라 가운데 큰 쪽의 신고값을 쓴다. "
              "지도에는 150억 달러 이상인 쌍만 그린다. EU 안의 교역은 각 나라가 신고한 역내 교역 값이다. 품목별 자료는 없다.")
TRADE_MIN_USD = 1.5e10
# Forty reporters are more than the UN Comtrade public preview allows in a day: bilateral totals from the IMF instead.
TRADE_SOURCE = "imf"
TRADE_CHAPTER_PAIRS = 60  # HS chapters only for the largest pairs (the preview API is rate-limited)

CITY_NOTE = ("도시는 UN 세계도시화전망 2025의 '도시화 정도(Degree of Urbanisation)' 도시다. 행정 구역이 아니라 이어진 시가지 덩어리라서 "
             "'파리'는 일드프랑스의 시가지 대부분을, '라인-루르'처럼 이어진 공업 지대는 몇 개의 큰 덩어리로 나뉜다.")
WIKIDATA_NOTE = "독일·프랑스·스페인 같은 서유럽은 아주 촘촘하고 발칸·벨라루스·몰도바는 성기다"
WIKIDATA_CHUNK = {"museums": 4, "universities": 10, "places": 20, "mines": 20, "military": 20, "heritage": 20}

PEDIA = [
    "프랑스·이탈리아·스페인·영국·아일랜드·헝가리·라트비아는 Natural Earth의 2단계 단위(데파르트망, 현, 주 등)를 상위 지역(레지옹, "
    "레조네, 자치 공동체, 잉글랜드의 9개 지역과 스코틀랜드·웨일스·북아일랜드 등)으로, 보스니아 헤르체고비나는 두 정치체(연방과 "
    "스릅스카 공화국)로 묶었습니다. 슬로베니아·몰타·북마케도니아·몰도바·"
    "룩셈부르크·몬테네그로·코소보는 나라 전체를 한 지역으로 그렸습니다. 육각형 한 칸은 20 km 반지름입니다.",
    "크림반도와 세바스토폴은 UN 총회 결의 68/262에 따라 우크라이나에 넣었습니다(동북아 지도에서 러시아에 넣지 않은 것과 같은 기준). "
    "북키프로스는 Natural Earth의 실효 지배 경계를 따라 외국 땅으로, 코소보는 별도의 나라로 그렸습니다. 아조레스·마데이라·카나리아 "
    "제도와 해외 영토는 지도 범위 밖이라 뺐습니다.",
]
FOREIGN_NOTE = "마흔 나라 밖의 땅(러시아, 튀르키예, 캅카스, 북아프리카, 그린란드 동해안 등)"

# Power plants shown on the map (MW); the Northeast Asia map uses 3,000 MW coal and 1,500 MW gas.
ENERGY_MIN = {"coal_plant": 1500, "gas_plant": 1000}
