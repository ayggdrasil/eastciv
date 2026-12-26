# 세계 문명 (eastciv): 실제 데이터로 그린 전략 게임 지도

![여섯 나라를 4X 전략 게임 지도처럼 그린 육각형 지형, 도시 배너, 렌즈 막대](docs/images/hero.png)

세계 전체와 동북아시아·동남아시아·남아시아·유럽·중동·아프리카를 문명(Civilization) 같은 턴제 전략 게임 지도로 그린 **시각화**입니다(게임이 아닙니다).
Andrej Karpathy의 [usaciv](https://karpathy.ai/usaciv)(미국판, MIT 라이선스, © 2026 Andrej Karpathy)의 화면 코드를 바탕으로, 데이터
파이프라인을 세계 공개 데이터로 새로 만들고 화면을 한국어로 옮겼습니다. 지어낸 숫자는 없습니다: 모든 타일·도시·숫자는 공개
데이터에서 왔고, 앱 안의 **연감**에 파일 단위(주소, 날짜, sha256)로 적혀 있습니다.

**English.** The whole world, and Northeast Asia, Southeast Asia, South Asia, Europe, the Middle East and Africa, drawn like a
4X strategy-game map from public data, built on Andrej Karpathy's [usaciv](https://karpathy.ai/usaciv) (MIT). The site opens in
English; the **한국어** button at the top right switches to Korean (every map has `<id>.html` in English and `<id>.ko.html` in Korean).
Run it with `uv run python -m pipeline serve`. The rest of this README is in Korean.

## 게임

오른쪽 위 **게임 / Play** 단추(또는 `P` 키)로 엽니다. 지도에서 이름이 모두 사라지고, 문제와 숫자는 그 지도의 실제 데이터에서 나옵니다.
일곱 지도 모두에서 두 언어로 됩니다.

- **오늘의 도전.** 다섯 문제. 날짜로 정해지므로 같은 지도에서는 누구에게나 같은 문제입니다. 하루에 처음 푼 점수가 기록으로 남고,
  결과를 `📍🟩 ⚔️🟨 …` 한 줄로 복사해 견줄 수 있습니다.
- **어디일까?** 도시나 나라(나라가 적은 지도에서는 성·도)를 지도에서 찍습니다. 점수는 지구 위의 실제 거리로 매깁니다.
- **수수께끼 도시.** 인구 순위, 지형, 위도, 1인당 GDP, 가까운 세계유산이 하나씩 나옵니다. 단서를 적게 볼수록 점수가 높습니다.
- **맞대결.** 두 도시 가운데 더 크거나, 부유하거나, 빽빽하거나, 북쪽에 있는 쪽을 고릅니다. 한 번 틀리면 끝나는 연승 게임입니다.

점수가 쌓이면 계급이 오르고, 정확히 찾은 곳은 지도에 깃발로 남습니다. 기록은 이 브라우저(`localStorage`)에만 저장됩니다.
규칙은 `web/js/ext/play/questions.js`에 있고, `node --test tests/play.test.mjs`가 일곱 지도의 실제 데이터로 검사합니다.

## 언어

화면은 영어가 기본이고 한국어도 그대로 있습니다. 오른쪽 위 **한국어 / English** 버튼으로 바꾸면 보던 화면(렌즈, 선택, 시점)을
그대로 다른 언어로 엽니다. 지도마다 영어 페이지 `<id>.html`과 한국어 페이지 `<id>.ko.html`이 있습니다(`tools/region_pages.py`가
`index.html`에서 만든다).

- **화면 글자**는 코드에 두 언어를 나란히 적었습니다: `tr("한국어", "English")` (`web/js/i18n.js`).
- **데이터 글자**는 파이프라인이 한국어로 씁니다. `tools/translate_data.py`가 지역마다 `web/data/<지역>/en.json`(그 지역 데이터의
  모든 한국어 문자열 → 영어)을 만들고, 영어 페이지는 파일을 읽을 때 바꿔 끼웁니다. 이름은 데이터의 영어 이름(Natural Earth,
  위키데이터)을, 조합된 문장은 패턴을, 나머지 고정 문장은 `tools/i18n/phrases_en.json`을 씁니다. 이름 수정은
  `tools/i18n/names_en.json`, 한 파일 안에서만 다르게 읽는 낱말(렌즈 이름 '나라' = Country, 일본의 나라 = Nara)은
  `tools/i18n/context_en.json`에 둡니다.
- `pipeline build`와 `pipeline all`은 끝에 번역표와 첫 화면용 파일을 다시 만듭니다. 새 한국어 문장이 생기면 번역되지 않은 채 남고 그 수가
  출력됩니다: `uv run python tools/translate_data.py --missing missing.json`으로 목록을 뽑아 `phrases_en.json`에 더하세요.

## 여덟 개의 지도

처음 열면 세계 지도가 영어로 나옵니다. 왼쪽 위의 지역 이름을 누르면 지도를 바꿉니다(지도마다 `world.html`, `europe.html`처럼 따로 된
페이지, 한국어는 `world.ko.html`, `europe.ko.html`).

| 지도 | 나라 | 육각형 | 성·도 | 도시 |
|---|---|---|---|---|
| **세계** (`world`, 기본) | UN 회원국 189개국(초소형 4개국 제외)·대만·코소보·팔레스타인·서사하라 + 그린란드·푸에르토리코 등 해외 영토 7곳 (200개) | 50 km, 394×208 | 1,554 | 1,858 |
| **동북아시아** (`neasia`) | 한국·북한·중국·일본·러시아·몽골 | 30 km, 187×179 | 213 | 712 |
| **동남아시아** (`seasia`) | 아세안 10개국 + 동티모르 | 20 km, 164×162 | 264 | 286 |
| **남아시아** (`southasia`) | 인도·파키스탄·방글라데시·아프가니스탄·네팔·스리랑카·부탄·몰디브 | 20 km, 113×158 | 110 | 707 |
| **유럽** (`europe`) | EU 27개국·영국·노르웨이·스위스·아이슬란드·우크라이나·벨라루스·몰도바·서발칸 (40개국) | 20 km, 123×150 | 498 | 386 |
| **중동** (`mideast`) | 튀르키예·이란·이라크·사우디아라비아·이집트·이스라엘·팔레스타인·걸프 6국·캅카스 3국 등 (19개국) | 20 km, 122×130 | 285 | 355 |
| **아프리카** (`africa`) | 아프리카 54개국 + 서사하라 | 30 km, 176×212 | 625 | 737 |
| **미국** (`us/`) | Andrej Karpathy의 원작 [usaciv](https://karpathy.ai/usaciv) 그대로 (영어) | | | |

미국 지도는 Karpathy가 공개한 원작(`usaciv-source.zip`에 든 빌드된 사이트)을 `web/us/`에 그대로 실었습니다. 바꾼 것은 왼쪽 위
이름을 다른 지도로 돌아가는 링크로 만든 것과, 소스 내려받기 링크를 karpathy.ai의 원본 주소로 바꾼 것뿐입니다.

## 실행

[uv](https://docs.astral.sh/uv/)만 있으면 됩니다(알맞은 Python을 알아서 받습니다).

```bash
uv run python -m pipeline serve        # http://127.0.0.1:8765
```

빌드된 데이터(`web/data/<지역>/`)가 들어 있어 이것만으로 열립니다. `web/`은 그대로 정적 호스팅에 올릴 수 있습니다.
배포용 묶음은 `uv run python -m pipeline package` → `eastciv.zip`.

원본에서 데이터를 다시 만들려면 지역마다:

```bash
uv run python -m pipeline all --region world       # 내려받기(캐시) → 가공 → web/data/world/*.json → 검사
```

```bash
uv run python -m pipeline all --region neasia
uv run python -m pipeline all --region seasia
uv run python -m pipeline all --region southasia
uv run python -m pipeline all --region europe
```

```bash
uv run python -m pipeline all --region mideast
```

```bash
uv run python -m pipeline all --region africa
```

원자료(`data/raw/`, 약 1.8 GB: 대부분 GHSL 인구 격자)는 모든 지역이 함께 쓰고, 가공 결과는 `data/interim/<지역>/`,
화면 데이터는 `web/data/<지역>/`에 따로 생깁니다. 래스터 자료를 읽느라 `numpy`와 `rasterio`가 필요하며, uv가 설치합니다.

### 새 지역 더하기

지역은 `pipeline/core/regions/<id>.py` 프로필 하나로 정해집니다: 나라 목록(색, 문장, 한국어 이름), 도법(알베르스 중앙 경선과
표준 위선, 세계 지도는 Equal Earth), 경도·위도 범위, 육각형 크기, 행정구역을 묶는 규칙(예: 프랑스의 데파르트망 → 레지옹), 교역·위키데이터 설정,
연감에 실을 설명. `regions/__init__.py`의 `ALL`과 `web/js/region.js`의 `REGIONS`에 더하고 `pipeline all --region <id>`를
돌리면 됩니다. 원자료가 모두 세계 단위라 어느 지역이든 같은 코드로 만들어집니다. 세계 지도(`world.py`)는 지역 프로필의 나라
항목과 이름 규칙을 가져다 쓰고, 넓이 26만 km² 이상이거나 인구 4천만 이상인 나라만 성·도로 나눕니다. 그 밖의 나라는 50 km
육각형으로는 성·도가 한두 칸밖에 안 되어 나라 전체를 한 지역으로 그립니다.

## 무엇이 들어 있나 (지도마다)

- **지도.** 알베르스 정적 원추 도법(세계 지도는 넓이가 정확한 Equal Earth 도법)으로 펼친 육각형 격자. 지형은 ETOPO1 고도, 토지피복은 ESA CCI 2020, 강과 호수는
  Natural Earth. 나라마다 고유 색, 국경은 금색 선. 지도에 들지 않은 이웃 나라는 안개 속에 그립니다.
- **성·도.** Natural Earth의 1단계 행정구역, 한국어 이름(`name_ko` + 수정). 너무 잘게 나뉜 나라는 상위 지역으로 묶었습니다
  (프랑스 13개 레지옹, 이탈리아 20개 주, 스페인 자치 공동체, 잉글랜드 9개 지역과 스코틀랜드·웨일스·북아일랜드, 필리핀 17개
  지방, 스리랑카 9개 주 등). 싱가포르·브루나이·슬로베니아처럼 작은 나라는 한 지역입니다.
- **도시.** UN 세계도시화전망 2025의 '도시화 정도' 도시(이어진 시가지 덩어리) 가운데 인구 20만 이상(세계 지도는 50만 이상) + 그런 도시가 없는
  성·도의 가장 큰 도시. 한국어 이름은 Natural Earth와 위키데이터, 나머지는 외래어 표기법에 맞춰 직접 적은 표
  (`pipeline/build/ko_cities.py`).
- **산출량.** 금 = GDP(구매력평가, 2024, Kummu 외 격자 GDP), 식량·생산 = GDP × 1차·2차 산업 비중(DOSE 지역 통계, 일관성
  검사에 걸리면 세계은행 국가 비중), 과학 = 위키데이터 대학 수, 문화 = 위키데이터 박물관 수. 도시 GDP는 UN 인구 × 도시 면적
  안의 1인당 GDP로 낸 추정치(≈).
- **렌즈 16종.** 인구 밀도, 인구 증감(2015→2025), 1인당 GDP, 경제 밀도, 1·2차 산업 비중, 대학·박물관 밀도, 지진(M5+ 수,
  최대 규모), 고도, 산림, 농경지, 논·관개 농지, 시가지, 나라.
- **자원.** 발전소(WRI 세계 발전소 DB, 유형별 기준 이상), 광산·유전·가스전(위키데이터), 논(관개 농지 50% 이상인 육각형, 벼농사
  지역만).
- **타일 개선.** 고속도로·간선도로·철도(Natural Earth를 육각형 연결로), 항구, 공항.
- **불가사의.** 유네스코 세계유산(위키데이터).
- **교역로.** 나라 사이의 2024년 상품 교역(UN Comtrade)과 주요 품목.
- **군사.** 위키데이터의 군사 기지(외국군 기지 표시)와 나라별 병력·국방비(세계은행).
- **도시 화면.** 도시를 누르면: 지도 위 도시권, 나라 전체의 연령·산업 구성(세계은행)을 사람 그림으로, 규칙으로 정한 지구,
  경제, 자원, 비슷한 도시 비교.
- **고문단.** 에너지·자원, 경제, 인구, 지식·문화, 땅, 재해(지진), 군사, 교역, 탐색기(아무 열이나 표·산점도로).

## 데이터 출처

| 출처 | 발행 | 쓰임 |
|---|---|---|
| Natural Earth 1:10m v5.1.2 | Natural Earth | 국경, 성·도, 호수, 강, 도로, 철도, 항구, 공항, 한국어 지명 |
| ETOPO1 (ERDDAP) | NOAA NCEI | 고도, 기복, 수심 |
| ESA CCI / C3S 토지피복 2020 | ESA, Copernicus (Planetary Computer) | 토지피복 |
| GHS-POP R2023A (2025, 2015) | EU JRC | 육각형 인구, 인구 밀도·증감 |
| 세계도시화전망 2025 | UN 경제사회처 인구국 | 도시, 도시 인구·면적·성장 |
| 격자 GDP 1990-2024 | Kummu 외 (Scientific Data 2025) | 금(GDP, PPP) |
| DOSE v2.14 | Wenz 외 (PIK) | 성·도 산업 비중 |
| 세계개발지표 | 세계은행 | 나라 패널, 명목 GDP, 인구 구성, 군사 |
| 세계 발전소 데이터베이스 v1.3 | WRI | 발전소 |
| ComCat | USGS | 지진 |
| UN Comtrade (공개 API) | UN 통계처 | 교역로 (동북아·동남아·남아시아) |
| 국제상품무역통계 IMTS | IMF | 교역로 (세계·유럽·중동·아프리카, 총액만) |
| 위키데이터 (WDQS, QLever) | 위키미디어 | 세계유산, 대학, 박물관, 광산, 군사 기지, 한국어 도시명 |

동북아 지도의 위키데이터는 공식 질의 서비스(WDQS)로, 나중 지도는 같은 데이터를 훨씬 빨리 내주는 프라이부르크 대학의
QLever로 받았습니다(실패하면 WDQS).

### 정직하게 읽기

- **금은 PPP GDP다.** 명목 GDP(세계은행)는 나라 패널과 경제 고문에 따로 있다. 북한은 세계은행 GDP가 없다.
- **도시는 행정 구역이 아니다.** '서울'은 인천과 경기도 대부분을, '파리'는 일드프랑스의 시가지 대부분을 포함한다. 갠지스
  평원과 케랄라처럼 농촌도 아주 조밀한 곳에서는 '하지푸르'(약 990만 명)처럼 작은 도시 이름을 단 거대한 덩어리가 생긴다:
  UN 자료 그대로다.
- **도시 GDP와 식량·생산은 추정치다.** 산업 비중은 성·도 값이라 같은 성·도의 도시는 같은 비중을 갖는다.
- **위키데이터 개수는 편집의 밀도도 반영한다.** 일본 박물관과 서유럽은 촘촘하고, 중국·북한·미얀마·발칸은 성기다.
- **국경은 Natural Earth 기본값(실효 지배)을 따른다.** 분쟁 지역에 대한 입장이 아니다. 크림반도는 UN 총회 결의 68/262에
  따라 우크라이나 땅이다(동북아 지도에서는 러시아에 넣지 않고, 유럽 지도에서는 우크라이나에 넣었다). 카슈미르는 실효 지배
  경계, 북키프로스는 외국 땅, 코소보는 별도의 나라로 그렸다. 대만은 요청된 나라가 아니어서 안개 속 이웃 나라로 둔다.
- **서사하라와 팔레스타인은 따로, 소말릴란드는 소말리아의 일부로 그렸다.** 서사하라는 UN의 비자치 지역이고, 이스라엘이 정한
  수도 예루살렘은 국제적으로 널리 인정되지 않는다. 이집트는 중동과 아프리카 두 지도에 모두 들어 있다.
- **세계 지도는 큰 나라만 성·도로 나눴다.** 50 km 육각형에서는 한국의 시·도도 한두 칸이라 한국·북한·핀란드·뉴질랜드 같은 나라는
  나라 전체가 한 지역이다. 모나코·바티칸·산마리노·리히텐슈타인·안도라와 작은 해외 영토, 남극은 빠져 있다. 북키프로스는 세계
  지도에서 키프로스로 그렸다. 세계은행은 대만 통계를 내지 않아 대만의 인구·경제는 격자 자료로만 센다.
- **세계·유럽·중동·아프리카의 교역은 IMF 총액이다.** UN Comtrade 공개 API의 하루 할당량 때문에, 품목별 구성이 없다.
- **지역 지도에서 해외 영토는 범위 밖이다.** 프랑스 해외 영토, 카나리아·아조레스·마데이라 제도, 세우타·멜리야는 빠져 있어 그 나라
  인구가 세계은행 값보다 조금 작다(세계 지도에는 세우타·멜리야 말고는 들어 있다).
- **WRI 발전소 DB는 2021년에 멈췄다.** 최근의 태양광·풍력은 많이 빠져 있다.

## 구조

```
pipeline/
  core/       공통: 캐시된 내려받기와 출처 기록(fetch.py), 지역 선택(region.py)과 지역 프로필(regions/*.py),
              도법(geo.py, npgeo.py), 육각형(hexgrid.py)
  sources/    출처마다 하나: fetch() → data/raw, process() → data/interim/<지역>/<id>.json
  build/      world → cells → economy → (lenses, resources, infrastructure, wonders, trade, districts, citizens,
              military, disasters, counties) → catalog
  check.py    web/data/<지역> 검사
web/          정적 사이트 (ES 모듈 + Canvas 2D, 프레임워크·빌드 없음). usaciv의 화면 코드를 이 데이터에 맞게 고쳤다.
  js/region.js  지도 목록과 지역 선택, 언어 전환
  js/ext/play/  게임: 규칙(questions.js), 실제 거리(geo.js), 기록(store.js), 지도 위 연출(fx.js), 소리(sound.js)
  js/i18n.js    페이지 언어, tr(한국어, 영어), 데이터 번역표 적용
  data/<지역>/  지역마다의 화면 데이터
  us/           Andrej Karpathy의 원작 usaciv (MIT, us/LICENSE.txt)
tools/        devserver.py: 캐시 없는 개발 서버 · region_pages.py: 지도마다 영어·한국어 페이지 ·
              translate_data.py + i18n/: 데이터의 영어 번역표(web/data/<지역>/en.json) ·
              pack_start.py: 첫 화면용 작은 파일(start.json, start.en.json, rivers.json, lens/)
```

`web/dev/`의 미술 갤러리와 예고편 제작기는 미국판 그대로라 이 데이터로는 맞지 않는다(배포 묶음에서 빠진다).

## 라이선스

**MIT License — Copyright (c) 2026 Andrej Karpathy.** [`LICENSE`](LICENSE)는 원저작자 Andrej Karpathy의
[usaciv](https://karpathy.ai/usaciv) 라이선스 원문 그대로입니다. 이 저장소는 usaciv의 파생물로, 화면 코드(`web/js`, `web/css`)와
파이프라인 골격(`pipeline/core`, 명령줄 도구)은 usaciv에서 왔고 그 라이선스를 따릅니다. `web/us/`는 usaciv 원작 사이트 자체입니다.
지역에 맞춘 출처·빌더와 한국어 번역도 같은 MIT 라이선스로 배포합니다.

라이선스는 코드에만 적용됩니다. 데이터는 각 출처의 라이선스를 따릅니다(대부분 CC BY 4.0, 퍼블릭 도메인, CC0: 위 표와 앱의
연감 참조). 화면의 모든 그림·아이콘은 코드로 그린 것이며 어떤 게임 회사와도 관계가 없습니다.
