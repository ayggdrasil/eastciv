// Economy advisor: GDP of the six countries (PPP and nominal), what they make, and the provinces and cities that lead.
import { REGION_TEXT, REGION } from "../../../region.js";
import { tr } from "../../../i18n.js";
import { esc, fin } from "../core/util.js";
import { pct, int, count3, money, signedPct } from "../core/fmt.js";
import { barList, stackedBars } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { section, tiles, segmented, lensButton, sourcesHtml, topBy } from "../core/view.js";
import { rowsHighlight } from "../core/data.js";
import { countryBars, countryHighlight, wbv } from "./_common.js";

const SECTOR_COLOR = { agriculture: "#7fbf3f", industry: "#d9823b", services: "#4f8ad6" };

export function mount(ctx) {
  const { app, data, el, link } = ctx;
  const { states, metros } = data.levels;
  const nat = data.nat;
  const nation = app.data.nation;

  el.insertAdjacentHTML("beforeend", tiles([
    { label: "GDP (PPP)", value: money(nat.gdp), sub: `${nat.gdp_year || ""} · ${tr("Kummu 외", "Kummu et al.")}` },
    { label: tr("명목 GDP", "Nominal GDP"), value: money(nat.gdp_nominal_usd), sub: tr("세계은행, 미국 달러", "World Bank, US dollars") },
    { label: tr("1인당 (PPP)", "Per person (PPP)"), value: money(nat.gdp_per_capita), sub: tr(`${REGION_TEXT.group} 평균`, `Average across ${REGION_TEXT.group}`) },
  ]));

  const cBody = section(el, { title: tr("나라별 GDP", "GDP by country"), note: tr("구매력평가(PPP) GDP와 명목 GDP. PPP는 같은 돈으로 살 수 있는 양을 맞춘 값이라 물가가 싼 나라" + (REGION === "neasia" ? "(중국·러시아·북한)" : "") + "에서 명목보다 크다.", "GDP at purchasing power parity (PPP) and nominal GDP. PPP adjusts for what the same money buys, so it is larger than nominal in countries where prices are low" + (REGION === "neasia" ? " (China, Russia, North Korea)" : "") + ".") });
  let gmode = "ppp";
  const gHost = document.createElement("div");
  segmented(cBody, { label: tr("기준", "Basis"), value: gmode, options: [{ value: "ppp", label: "PPP" }, { value: "nominal", label: tr("명목", "Nominal") }, { value: "pc", label: tr("1인당 PPP", "PPP per person") }], onChange: (v) => { gmode = v; drawG(); } });
  cBody.appendChild(gHost);
  function drawG() {
    gHost.innerHTML = "";
    countryBars(gHost, ctx, {
      rank: true, ariaLabel: tr("나라별 GDP", "GDP by country"),
      value: (c) => (gmode === "ppp" ? c.gdp : gmode === "nominal" ? c.gdp_nominal_usd : c.gdp_per_capita),
      text: (c, v) => money(v),
      sub: (c) => (gmode === "ppp" ? tr(`명목 ${money(c.gdp_nominal_usd)}`, `Nominal ${money(c.gdp_nominal_usd)}`) : gmode === "nominal" ? `${c.gdp_nominal_year || ""}${c.iso3 === "PRK" ? tr(" · 자료 없음", " · no data") : ""}` : tr(`명목 1인당 ${money(wbv(c, "NY.GDP.PCAP.CD"))}`, `Nominal per person ${money(wbv(c, "NY.GDP.PCAP.CD"))}`)),
    });
    if (gmode === "nominal" && REGION === "neasia") gHost.insertAdjacentHTML("beforeend", `<p class="adv-note">${tr("세계은행은 북한의 GDP를 내지 않는다. 중국에는 홍콩·마카오를 더했다.", "The World Bank publishes no GDP for North Korea. China includes Hong Kong and Macao.")}</p>`);
  }
  drawG();

  const sBody0 = section(el, { title: tr("무엇을 만드는가", "What they make"), note: tr("GDP 가운데 1차(농림어업)·2차(광공업·건설)·3차(서비스업) 산업의 몫. 성·도별 비중(DOSE, 또는 세계은행 국가 비중)을 더한 값.", "The share of GDP from agriculture (primary), industry (secondary: mining, manufacturing, construction) and services (tertiary). Summed from province shares (DOSE, or the World Bank national share).") });
  const keys = Object.entries(nation.industries || {}).map(([k, label]) => ({ key: k, label, color: SECTOR_COLOR[k] || "#888" }));
  stackedBars(sBody0, {
    normalize: true, keys, fmt: (v) => pct(v, 0), ariaLabel: tr("나라별 산업 구조", "Industry mix by country"),
    rows: (data.countries || []).filter((c) => c.sectors).map((c) => ({ key: c.iso3, label: `${c.emblem || ""} ${c.short}`, parts: c.sectors, c, text: money(c.gdp) })),
    onHover: (x) => link.hover(x ? countryHighlight(x.row.c) : null),
    onClick: (x) => link.base(countryHighlight(x.row.c), { frame: true }),
  });

  // --- provinces & cities leaderboards ---------------------------------------------------------------------------
  const lBody = section(el, { title: tr("앞서가는 곳", "Who leads"), note: tr("GDP와 1인당 GDP 순위. 도시 GDP는 도시 면적 안의 1인당 GDP × 인구로 낸 추정치(≈).", "Rankings by GDP and GDP per person. City GDP is an estimate (≈): GDP per person in the city's area × population.") });
  let lv = "metros", lm = "gdp";
  const lHost = document.createElement("div");
  const row = document.createElement("div");
  row.className = "adv-row";
  lBody.appendChild(row);
  segmented(row, { label: tr("구역", "Level"), value: lv, options: [{ value: "metros", label: tr("도시", "Cities") }, { value: "states", label: tr("성·도", "Provinces") }], onChange: (v) => { lv = v; drawL(); } });
  segmented(row, { label: tr("순위", "Rank by"), value: lm, options: [{ value: "gdp", label: "GDP" }, { value: "pc", label: tr("1인당", "Per person") }, { value: "ind", label: tr("2차 산업 비중", "Industry share") }], onChange: (v) => { lm = v; drawL(); } });
  lBody.appendChild(lHost);
  function drawL() {
    lHost.innerHTML = "";
    const L = data.levels[lv];
    const f = { gdp: (r) => r.v.gdp, pc: (r) => r.v.gdp_pc, ind: (r) => r.v.industry_share }[lm];
    const list = topBy(L.rows, f, { n: 12, min: lm === "gdp" ? 0 : lv === "metros" ? 1e6 : 1e5 });
    barList(lHost, {
      rank: true, ariaLabel: tr("경제 순위", "Economy ranking"),
      rows: list.map((x) => ({ key: x.r.key, label: x.r.name, sub: x.r.v.country, value: x.v, text: lm === "ind" ? pct(x.v) : `${lv === "metros" ? "≈" : ""}${money(x.v)}`, row: x.r })),
      onHover: (r) => link.hover(r ? rowsHighlight(L, [r.row]) : null),
      onClick: (r) => L.focus(r.row),
    });
    if (lm !== "gdp") lHost.insertAdjacentHTML("beforeend", `<p class="adv-note">${lv === "metros" ? tr("인구 100만 이상 도시만.", "Cities of 1 million or more only.") : tr("인구 10만 이상 성·도만.", "Provinces of 100,000 or more only.")}</p>`);
  }
  drawL();

  const tBody = section(el, { title: tr("성·도 표", "Province table"), note: tr("모든 성·도의 GDP, 1인당 GDP, 산업 비중.", "GDP, GDP per person and industry share for every province.") });
  const lensRow = document.createElement("div");
  lensRow.className = "adv-row";
  for (const [id, label] of [["gdp_pc", tr("1인당 GDP 렌즈", "GDP per person lens")], ["gdp_density", tr("경제 밀도 렌즈", "Economic density lens")], ["industry_share", tr("2차 산업 렌즈", "Industry lens")]]) {
    const b = lensButton(app, id, label);
    if (b) lensRow.appendChild(b);
  }
  tBody.appendChild(lensRow);
  const table = createTable(tBody, {
    caption: tr("성·도 경제", "Province economy"), search: tr("성·도 검색", "Search provinces"), rank: true, maxHeight: 320, rows: states.rows.filter((r) => fin(r.v.gdp)),
    columns: [
      { key: "name", label: tr("성·도", "Province"), align: "l", width: "minmax(0,1.3fr)", value: (r) => r.name, text: (r) => r.name },
      { key: "country", label: tr("나라", "Country"), align: "l", width: "52px", value: (r) => r.v.country, text: (r) => r.v.country },
      { key: "gdp", label: "GDP", value: (r) => r.v.gdp, text: (r) => money(r.v.gdp) },
      { key: "gdp_pc", label: tr("1인당", "Per person"), value: (r) => r.v.gdp_pc, text: (r) => money(r.v.gdp_pc) },
      { key: "ind", label: tr("2차", "Industry"), value: (r) => r.v.industry_share, text: (r) => pct(r.v.industry_share, 0), hideBelow: 380 },
    ],
    sort: { key: "gdp", dir: "desc" },
    onHover: (r) => link.hover(r ? rowsHighlight(states, [r]) : null),
    onClick: (r) => states.focus(r),
  });

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["kummu_gdp", "dose", "worldbank"], [
    tr("GDP는 PPP(국제달러)다. 명목 GDP는 세계은행의 나라 단위 값뿐이다.", "GDP is PPP (international dollars). Nominal GDP is only the World Bank's country-level figure."),
    tr("성·도 GDP는 Kummu 외의 격자 GDP를 육각형으로 더한 값으로, 각국 통계청의 지역 GDP를 행정구역 2단계까지 나눠 인구에 곱한 추정이다.", "Province GDP is the Kummu et al. gridded GDP summed over hexagons: an estimate that splits national statistics offices' regional GDP down to the second administrative level and scales it by population."),
    tr("산업 비중은 DOSE(2017-2019)의 성·도 값이고, 한국·러시아·몽골은 DOSE가 세계은행 국가 비중과 크게 어긋나 국가 비중을 썼다.", "Industry shares are DOSE (2017-2019) province values. For South Korea, Russia and Mongolia, where DOSE departs widely from the World Bank national shares, the national shares are used."),
  ]));

  return {
    onMapHover(h) {
      const r = h.cell >= 0 ? states.rowAtCell(h.cell) : null;
      table.setHot(r ? r.key : null);
    },
  };
}
