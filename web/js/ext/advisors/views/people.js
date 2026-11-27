// People advisor: where the 1.8 billion live, where they are moving, and how the six countries compare.
import { REGION_TEXT } from "../../../region.js";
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
    { label: "인구", value: count3(nat.population), sub: `${REGION_TEXT.group}, 2025` },
    { label: "2015 → 2025", value: signedPct(nat.growth), sub: "GHSL 추계" },
    { label: "1,000만 도시", value: int(big), sub: `지도의 도시 ${int(metros.rows.length)}곳 가운데` },
  ]));

  // --- countries --------------------------------------------------------------------------------------------------
  const cBody = section(el, { title: "나라별 인구", note: "육각형마다 GHS-POP 2025 격자를 더한 인구(괄호 안은 세계은행 공식 인구). 올리면 그 나라가 지도에서 밝아진다." });
  countryBars(cBody, ctx, {
    value: (c) => c.population, text: (c, v) => count3(v), rank: true, ariaLabel: "나라별 인구",
    sub: (c) => `${signedPct(c.growth)} · 세계은행 ${count3(c.population_wb)}`,
  });
  const ageBody = section(el, { title: REGION_TEXT.short === "동북아" || REGION_TEXT.short === "유럽" ? "늙어 가는 나라들" : "나이와 출산", note: "65세 이상 인구 비율과 합계 출산율(세계은행)." + (REGION_TEXT.short === "동북아" ? " 동북아는 세계에서 가장 빨리 늙는 지역이다." : "") });
  countryBars(ageBody, ctx, {
    value: (c) => wbv(c, "SP.POP.65UP.TO.ZS"), text: (c, v) => `${v.toFixed(1)}%`, ariaLabel: "65세 이상 비율",
    sub: (c) => (fin(wbv(c, "SP.DYN.TFRT.IN")) ? `출산율 ${wbv(c, "SP.DYN.TFRT.IN").toFixed(2)} · 기대 수명 ${wbv(c, "SP.DYN.LE00.IN")?.toFixed(1) ?? "–"}세` : ""),
  });

  // --- cities -----------------------------------------------------------------------------------------------------
  const mBody = section(el, { title: "도시", note: "UN 세계도시화전망 2025의 도시권(도시화 정도). 올리면 지도에서 찾고, 누르면 그 도시가 열린다." });
  let mode = "pop";
  const mHost = document.createElement("div");
  segmented(mBody, {
    label: "순위", value: mode,
    options: [{ value: "pop", label: "인구" }, { value: "grow", label: "빨리 느는 곳" }, { value: "shrink", label: "줄어드는 곳" }, { value: "dense", label: "밀도" }],
    onChange: (v) => { mode = v; drawCities(); },
  });
  mBody.appendChild(mHost);
  function drawCities() {
    mHost.innerHTML = "";
    const f = { pop: (r) => r.v.population, grow: (r) => r.v.growth, shrink: (r) => r.v.growth, dense: (r) => r.v.density }[mode];
    const list = topBy(metros.rows, f, { n: 12, asc: mode === "shrink", min: mode === "pop" ? 0 : 500000 });
    barList(mHost, {
      rank: true, diverging: mode === "grow" || mode === "shrink", ariaLabel: "도시 순위",
      rows: list.map((x) => ({
        key: x.r.key, label: x.r.name, sub: x.r.v.country, value: x.v, row: x.r,
        text: mode === "pop" ? count3(x.v) : mode === "dense" ? `${int(x.v)}/km²` : signedPct(x.v),
        tone: mode === "grow" || mode === "shrink" ? (x.v >= 0 ? "good" : "bad") : undefined,
      })),
      onHover: (r) => link.hover(r ? rowsHighlight(metros, [r.row]) : null),
      onClick: (r) => metros.focus(r.row),
    });
    if (mode !== "pop") mHost.insertAdjacentHTML("beforeend", `<p class="adv-note">인구 50만 이상 도시만. 성장은 2020→2025년(UN 추계).</p>`);
  }
  drawCities();

  // --- provinces --------------------------------------------------------------------------------------------------
  const sBody = section(el, { title: "성·도", note: "213개 성·도·현·주. 열을 누르면 정렬, 행에 올리면 지도에서 테두리, 누르면 열린다." });
  const lensRow = document.createElement("div");
  lensRow.className = "adv-row";
  for (const [id, label] of [["density", "인구 밀도 렌즈"], ["growth", "인구 증감 렌즈"]]) {
    const b = lensButton(app, id, label);
    if (b) lensRow.appendChild(b);
  }
  sBody.appendChild(lensRow);
  const table = createTable(sBody, {
    caption: "성·도 인구", search: "성·도 검색", rank: true, maxHeight: 320, rows: states.rows.filter((r) => fin(r.v.population)),
    searchText: (r) => `${r.name} ${r.v.country} ${app.data.states?.[r.ref]?.name_en || ""}`,
    columns: [
      { key: "name", label: "성·도", align: "l", width: "minmax(0,1.3fr)", value: (r) => r.name, text: (r) => r.name },
      { key: "country", label: "나라", align: "l", width: "52px", value: (r) => r.v.country, text: (r) => r.v.country },
      { key: "population", label: "인구", value: (r) => r.v.population, text: (r) => count3(r.v.population) },
      { key: "growth", label: "증감", value: (r) => r.v.growth, text: (r) => signedPct(r.v.growth) },
      { key: "density", label: "밀도", value: (r) => r.v.density, text: (r) => (fin(r.v.density) ? int(r.v.density) : "–"), hideBelow: 360 },
    ],
    sort: { key: "population", dir: "desc" },
    onHover: (r) => link.hover(r ? rowsHighlight(states, [r]) : null),
    onClick: (r) => states.focus(r),
  });

  // --- scatter: density vs GDP per person -----------------------------------------------------------------------
  const pBody = section(el, { title: "밀도와 부", note: "성·도마다 인구 밀도(가로, 로그)와 1인당 GDP(세로, 로그). 색은 나라. 끌어서 무리를 고르면 지도에서 밝아진다." });
  const colorOf = Object.fromEntries((data.countries || []).map((c) => [c.short, c.color]));
  const pts = states.rows.filter((r) => fin(r.v.density) && r.v.density > 0 && fin(r.v.gdp_pc)).map((r) => ({ key: r.key, x: r.v.density, y: r.v.gdp_pc, s: r.v.population, c: r.v.country, label: r.name, sub: r.v.country, row: r }));
  createScatter(pBody, {
    points: pts, height: 280,
    x: { label: "인구 밀도 (명/km²)", fmt: (v) => count3(v), log: true },
    y: { label: "1인당 GDP (PPP)", fmt: (v) => `$${count3(v)}`, log: true },
    size: { label: "인구", fmt: count3, max: 12, min: 2 },
    color: (c) => colorOf[c] || "#e0b54c",
    labels: [...pts].sort((a, b) => b.s - a.s).slice(0, 12).map((p) => p.key),
    onHover: (p) => link.hover(p ? rowsHighlight(states, [p.row]) : null),
    onClick: (p) => states.focus(p.row),
    onBrush: (set) => link.base(set ? rowsHighlight(states, states.rows.filter((r) => set.has(r.key)), { dim: true }) : null),
  });

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["ghsl_pop", "wup_cities", "worldbank"], [
    "성·도 인구는 GHSL 격자 추계(2025)를 육각형으로 더한 값이라 공식 통계와 몇 % 다를 수 있다.",
    "도시는 UN의 '도시화 정도' 도시권이다: 행정 구역이 아니라 이어진 시가지 덩어리다.",
    "2020년대 도시 인구는 UN 추계다(2018년 이후 인구조사를 반영했지만 해마다 새로 세지는 않는다).",
  ]));

  return {
    onMapHover(h) {
      const r = h.cell >= 0 ? states.rowAtCell(h.cell) : null;
      table.setHot(r ? r.key : null);
    },
  };
}
