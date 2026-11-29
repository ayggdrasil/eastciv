// People advisor: where the 1.8 billion live, where they are moving, and how the six countries compare.
import { REGION_TEXT, REGION } from "../../../region.js";
import { tr } from "../../../i18n.js";
import { esc, fin } from "../core/util.js";
import { pct, int, count3, signedPct } from "../core/fmt.js";
import { barList } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { createScatter } from "../core/scatter.js";
import { section, tiles, segmented, lensButton, sourcesHtml, topBy } from "../core/view.js";
import { rowsHighlight } from "../core/data.js";
import { countryBars, wbv } from "./_common.js";

export function mount(ctx) {
  const { app, data, el, link } = ctx;
  const { states, metros } = data.levels;
  const nat = data.nat;
  const big = metros.rows.filter((r) => r.v.population >= 10e6).length;

  el.insertAdjacentHTML("beforeend", tiles([
    { label: tr("인구", "Population"), value: count3(nat.population), sub: `${REGION_TEXT.group}, 2025` },
    { label: "2015 → 2025", value: signedPct(nat.growth), sub: tr("GHSL 추계", "GHSL estimate") },
    { label: tr("1,000만 도시", "Cities of 10M+"), value: int(big), sub: tr(`지도의 도시 ${int(metros.rows.length)}곳 가운데`, `of ${int(metros.rows.length)} cities on the map`) },
  ]));

  // --- countries --------------------------------------------------------------------------------------------------
  const cBody = section(el, { title: tr("나라별 인구", "Population by country"), note: tr("육각형마다 GHS-POP 2025 격자를 더한 인구(괄호 안은 세계은행 공식 인구). 올리면 그 나라가 지도에서 밝아진다.", "Population summed from the GHS-POP 2025 grid over each hex (the World Bank official figure is shown beside it). Hover to light up the country on the map.") });
  countryBars(cBody, ctx, {
    value: (c) => c.population, text: (c, v) => count3(v), rank: true, ariaLabel: tr("나라별 인구", "Population by country"),
    sub: (c) => tr(`${signedPct(c.growth)} · 세계은행 ${count3(c.population_wb)}`, `${signedPct(c.growth)} · World Bank ${count3(c.population_wb)}`),
  });
  const ageBody = section(el, { title: REGION === "neasia" || REGION === "europe" ? tr("늙어 가는 나라들", "Aging countries") : tr("나이와 출산", "Age and births"), note: tr("65세 이상 인구 비율과 합계 출산율(세계은행).", "Share of people aged 65 and over, and the total fertility rate (World Bank).") + (REGION === "neasia" ? tr(" 동북아는 세계에서 가장 빨리 늙는 지역이다.", " Northeast Asia is the fastest-aging region in the world.") : "") });
  countryBars(ageBody, ctx, {
    value: (c) => wbv(c, "SP.POP.65UP.TO.ZS"), text: (c, v) => `${v.toFixed(1)}%`, ariaLabel: tr("65세 이상 비율", "Share aged 65 and over"),
    sub: (c) => (fin(wbv(c, "SP.DYN.TFRT.IN")) ? tr(`출산율 ${wbv(c, "SP.DYN.TFRT.IN").toFixed(2)} · 기대 수명 ${wbv(c, "SP.DYN.LE00.IN")?.toFixed(1) ?? "–"}세`, `Fertility ${wbv(c, "SP.DYN.TFRT.IN").toFixed(2)} · life expectancy ${wbv(c, "SP.DYN.LE00.IN")?.toFixed(1) ?? "–"}`) : ""),
  });

  // --- cities -----------------------------------------------------------------------------------------------------
  const mBody = section(el, { title: tr("도시", "Cities"), note: tr("UN 세계도시화전망 2025의 도시권(도시화 정도). 올리면 지도에서 찾고, 누르면 그 도시가 열린다.", "Metro areas from the UN World Urbanization Prospects 2025 (degree of urbanisation). Hover to find one on the map; click to open the city.") });
  let mode = "pop";
  const mHost = document.createElement("div");
  segmented(mBody, {
    label: tr("순위", "Rank by"), value: mode,
    options: [{ value: "pop", label: tr("인구", "Population") }, { value: "grow", label: tr("빨리 느는 곳", "Fastest growing") }, { value: "shrink", label: tr("줄어드는 곳", "Shrinking") }, { value: "dense", label: tr("밀도", "Density") }],
    onChange: (v) => { mode = v; drawCities(); },
  });
  mBody.appendChild(mHost);
  function drawCities() {
    mHost.innerHTML = "";
    const f = { pop: (r) => r.v.population, grow: (r) => r.v.growth, shrink: (r) => r.v.growth, dense: (r) => r.v.density }[mode];
    const list = topBy(metros.rows, f, { n: 12, asc: mode === "shrink", min: mode === "pop" ? 0 : 500000 });
    barList(mHost, {
      rank: true, diverging: mode === "grow" || mode === "shrink", ariaLabel: tr("도시 순위", "City ranking"),
      rows: list.map((x) => ({
        key: x.r.key, label: x.r.name, sub: x.r.v.country, value: x.v, row: x.r,
        text: mode === "pop" ? count3(x.v) : mode === "dense" ? `${int(x.v)}/km²` : signedPct(x.v),
        tone: mode === "grow" || mode === "shrink" ? (x.v >= 0 ? "good" : "bad") : undefined,
      })),
      onHover: (r) => link.hover(r ? rowsHighlight(metros, [r.row]) : null),
      onClick: (r) => metros.focus(r.row),
    });
    if (mode !== "pop") mHost.insertAdjacentHTML("beforeend", `<p class="adv-note">${tr("인구 50만 이상 도시만. 성장은 2020→2025년(UN 추계).", "Only cities of 500,000 people or more. Growth is 2020→2025 (UN estimate).")}</p>`);
  }
  drawCities();

  // --- provinces --------------------------------------------------------------------------------------------------
  const sBody = section(el, { title: tr("성·도", "Provinces"), note: tr("213개 성·도·현·주. 열을 누르면 정렬, 행에 올리면 지도에서 테두리, 누르면 열린다.", "213 provinces, prefectures and states. Click a column to sort; hover a row to outline it on the map; click to open it.") });
  const lensRow = document.createElement("div");
  lensRow.className = "adv-row";
  for (const [id, label] of [["density", tr("인구 밀도 렌즈", "Population density lens")], ["growth", tr("인구 증감 렌즈", "Population change lens")]]) {
    const b = lensButton(app, id, label);
    if (b) lensRow.appendChild(b);
  }
  sBody.appendChild(lensRow);
  const table = createTable(sBody, {
    caption: tr("성·도 인구", "Province population"), search: tr("성·도 검색", "Search provinces"), rank: true, maxHeight: 320, rows: states.rows.filter((r) => fin(r.v.population)),
    searchText: (r) => `${r.name} ${r.v.country} ${app.data.states?.[r.ref]?.name_en || ""}`,
    columns: [
      { key: "name", label: tr("성·도", "Province"), align: "l", width: "minmax(0,1.3fr)", value: (r) => r.name, text: (r) => r.name },
      { key: "country", label: tr("나라", "Country"), align: "l", width: "52px", value: (r) => r.v.country, text: (r) => r.v.country },
      { key: "population", label: tr("인구", "Population"), value: (r) => r.v.population, text: (r) => count3(r.v.population) },
      { key: "growth", label: tr("증감", "Change"), value: (r) => r.v.growth, text: (r) => signedPct(r.v.growth) },
      { key: "density", label: tr("밀도", "Density"), value: (r) => r.v.density, text: (r) => (fin(r.v.density) ? int(r.v.density) : "–"), hideBelow: 360 },
    ],
    sort: { key: "population", dir: "desc" },
    onHover: (r) => link.hover(r ? rowsHighlight(states, [r]) : null),
    onClick: (r) => states.focus(r),
  });

  // --- scatter: density vs GDP per person -----------------------------------------------------------------------
  const pBody = section(el, { title: tr("밀도와 부", "Density and wealth"), note: tr("성·도마다 인구 밀도(가로, 로그)와 1인당 GDP(세로, 로그). 색은 나라. 끌어서 무리를 고르면 지도에서 밝아진다.", "Each province by population density (across, log) and GDP per person (up, log). Colour is the country. Drag to select a group; they light up on the map.") });
  const colorOf = Object.fromEntries((data.countries || []).map((c) => [c.short, c.color]));
  const pts = states.rows.filter((r) => fin(r.v.density) && r.v.density > 0 && fin(r.v.gdp_pc)).map((r) => ({ key: r.key, x: r.v.density, y: r.v.gdp_pc, s: r.v.population, c: r.v.country, label: r.name, sub: r.v.country, row: r }));
  createScatter(pBody, {
    points: pts, height: 280,
    x: { label: tr("인구 밀도 (명/km²)", "Population density (people/km²)"), fmt: (v) => count3(v), log: true },
    y: { label: tr("1인당 GDP (PPP)", "GDP per person (PPP)"), fmt: (v) => `$${count3(v)}`, log: true },
    size: { label: tr("인구", "Population"), fmt: count3, max: 12, min: 2 },
    color: (c) => colorOf[c] || "#e0b54c",
    labels: [...pts].sort((a, b) => b.s - a.s).slice(0, 12).map((p) => p.key),
    onHover: (p) => link.hover(p ? rowsHighlight(states, [p.row]) : null),
    onClick: (p) => states.focus(p.row),
    onBrush: (set) => link.base(set ? rowsHighlight(states, states.rows.filter((r) => set.has(r.key)), { dim: true }) : null),
  });

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["ghsl_pop", "wup_cities", "worldbank"], [
    tr("성·도 인구는 GHSL 격자 추계(2025)를 육각형으로 더한 값이라 공식 통계와 몇 % 다를 수 있다.", "Province population is the GHSL grid estimate (2025) summed over hexes, so it can differ from official statistics by a few percent."),
    tr("도시는 UN의 '도시화 정도' 도시권이다: 행정 구역이 아니라 이어진 시가지 덩어리다.", "Cities are UN 'degree of urbanisation' metro areas: continuous built-up areas, not administrative districts."),
    tr("2020년대 도시 인구는 UN 추계다(2018년 이후 인구조사를 반영했지만 해마다 새로 세지는 않는다).", "City populations for the 2020s are UN estimates (they reflect censuses since 2018 but are not recounted every year)."),
  ]));

  return {
    onMapHover(h) {
      const r = h.cell >= 0 ? states.rowAtCell(h.cell) : null;
      table.setHot(r ? r.key : null);
    },
  };
}
