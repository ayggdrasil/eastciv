// The city screen: a docked dashboard (a bottom sheet on phones) with the header (and its city-type badge),
// Citizens (figure rows from citizens.json: the country's national mix), Districts (districts.json, rule-based),
// Economy, Resources and Compare. Plain HTML strings + inline SVG charts; render(el, model, handlers) fills `el`.
// The citizens and districts files load on demand (h.loadData) and fill their sections when they arrive.
import { REGION_TEXT } from "../../region.js";
import { tr } from "../../i18n.js";
import { esc, int, pct } from "../../format.js";
import { compact, money, popShort, yieldValue } from "./fmt.js";
import { icon, glyph } from "../../ui/icon.js";
import { css } from "../../color.js";
import { isCapital } from "../../world.js";
import { sparkline, meter, bar } from "./charts.js";
import { popSeries, rankCount, resourceValue, LAND } from "./model.js";
import { citizensHtml, mountCitizens } from "./citizens.js";
import { badgeHtml, cityDistricts, districtsHtml } from "./districts.js";

const TABS = [
  ["citizens", tr("시민", "Citizens"), "pop"],
  ["districts", tr("지구", "Districts"), "l-developed"],
  ["economy", tr("경제", "Economy"), "y-gold"],
  ["resources", tr("자원", "Resources"), "resources"],
  ["compare", tr("비교", "Compare"), "layers"],
];

const signed = (g, d = 1) => (g == null ? "–" : `${g >= 0 ? "+" : "−"}${Math.abs(g * 100).toFixed(d)}%`);
const rankCache = new WeakMap();
function countOf(cities, key) {
  let m = rankCache.get(cities);
  if (!m) rankCache.set(cities, (m = new Map()));
  if (!m.has(key)) m.set(key, rankCount(cities, key));
  return m.get(key);
}
const countryOf = (m) => (m.nation.countries || []).find((c) => c.iso3 === m.city.country) || null;

function rankBadge(rank, of, label, tip) {
  if (rank == null) return "";
  const tier = rank <= 10 ? "gold" : rank <= 50 ? "silver" : "bronze";
  return `<div class="cv-rank ${tier}" title="${esc(tip || tr(`${label}: 지도의 도시 ${of}곳 가운데 ${rank}위 (1 = 가장 큼)`, `${label}: #${rank} of ${of} cities on the map (1 = largest)`))}">
    <span class="cv-medal">${tr(`${rank}위`, `#${rank}`)}</span><span class="cv-rank-l">${esc(label)}</span></div>`;
}

function lqBadge(lq, ref = tr("나라", "country")) {
  if (lq == null) return "";
  const tip = tr(`이 비중은 ${ref} 전체의 ${lq.toFixed(2)}배`, `This share is ${lq.toFixed(2)}× the overall share of ${ref}`);
  const cls = lq >= 1.25 ? "hi" : lq <= 0.75 ? "lo" : "mid";
  return `<span class="cv-lq ${cls}" title="${esc(tip)}">×${lq.toFixed(1)}</span>`;
}

// --- header --------------------------------------------------------------------------------------------------------
function header(m) {
  const c = m.city;
  const cities = m.cityList;
  const col = css(m.stateRGB);
  const co = countryOf(m);
  const chips = m.states.map((s) => (s.index >= 0
    ? `<button class="chip" data-state="${s.index}" title="${esc(tr(`${s.name} 열기`, `Open ${s.name}`))}">${esc(s.name)}</button>`
    : `<span class="chip">${esc(s.abbr)}</span>`)).join("") + (co ? `<span class="chip">${esc(co.emblem || "")} ${esc(co.short)}</span>` : "");
  const g = Number.isFinite(c.growth) ? c.growth : null;
  const yrs = Array.isArray(c.growth_years) ? c.growth_years : null;
  const growth = g == null ? "" : `<span class="cv-growth ${g >= 0 ? "good" : "bad"}" title="${tr("인구 변화", "Population change")} ${yrs ? `${yrs[0]}–${yrs[1]}` : ""}, UN WUP 2025">${g >= 0 ? "▲" : "▼"} ${Math.abs(g * 100).toFixed(1)}%${yrs ? ` <small>${tr(`${yrs[0]}년 이후`, `since ${yrs[0]}`)}</small>` : ""}</span>`;
  const perCap = c.gdp != null && c.population ? c.gdp / c.population : null;
  const r = c.ranks || {};
  const N = (k) => countOf(cities, k);
  return `
  <div class="sheet-grip cv-grip" aria-hidden="true"></div>
  <header class="cv-head" style="--sc:${col}">
    <div class="cv-ribbon" aria-hidden="true"></div>
    <button class="icon-btn cv-close" data-close aria-label="${tr("도시 화면 닫기 (Esc)", "Close the city screen (Esc)")}" title="${tr("지도로 돌아가기 (Esc)", "Back to the map (Esc)")}">${icon("close", "✕", { size: 13 })}</button>
    <div class="cv-kind">${tr("도시 화면 · ", "City screen · ")}${c.metro === false ? tr("성·도의 중심 도시", "Main city of the province") : tr("도시권 (UN 도시화 정도)", "Metro area (UN degree of urbanisation)")}</div>
    <div class="cv-title">
      <div class="cv-crest" aria-hidden="true"><span>${esc(popShort(c.population))}</span></div>
      <div class="cv-tt">
        <h2 class="cv-name" tabindex="-1">${isCapital(c) ? `<span class="cv-cap" title="${tr("수도", "Capital")}">★</span> ` : ""}${esc(c.name)}</h2>
        <div class="cv-full">${esc(c.name_en || "")}</div>
        <div class="cv-typeslot" data-ctype></div>
        ${chips ? `<div class="chips">${chips}</div>` : ""}
      </div>
    </div>
    <div class="cv-headline">
      <div class="cv-big"><span class="lbl">${icon("pop", "👥", { size: 13 })} ${tr("인구 2025", "Population 2025")}</span><b>${int(c.population)}</b>${growth}</div>
      <div class="cv-big"><span class="lbl">${icon("y-gold", "💰", { size: 13 })} ≈ GDP (PPP${c.gdp_year ? `, ${c.gdp_year}` : ""})</span><b>${money(c.gdp)}</b>${
        perCap != null ? `<span class="cv-sub">${tr(`1인당 ${money(perCap)}`, `${money(perCap)} per person`)}</span>` : ""}</div>
    </div>
    <div class="cv-ranks" aria-label="${tr(`지도의 도시 ${cities.length}곳 가운데 순위`, `Ranks among ${cities.length} cities on the map`)}">
      ${rankBadge(r.population, N("population"), tr("인구", "Population"))}
      ${rankBadge(r.gdp, N("gdp"), "GDP")}
      ${rankBadge(r.gdp_per_capita, N("gdp_per_capita"), tr("1인당 GDP", "GDP / person"))}
      ${rankBadge(r.growth, N("growth"), tr("성장", "Growth"), r.growth != null ? tr(`인구 성장: ${N("growth")}곳 가운데 ${r.growth}위 (1 = 가장 빠름)`, `Population growth: #${r.growth} of ${N("growth")} (1 = fastest)`) : "")}
    </div>
  </header>
  <nav class="cv-tabs" aria-label="${tr("도시 화면 구역", "City screen sections")}">
    ${TABS.map(([id, label, ic]) => `<button type="button" data-tab="${id}">${icon(ic, "•", { size: 14 })}<span>${label}</span></button>`).join("")}
  </nav>`;
}

// --- citizens ------------------------------------------------------------------------------------------------------
function citizens(m) {
  const c = m.city;
  const co = countryOf(m);
  const series = popSeries(c);
  const ch = series.length >= 2 ? series.at(-1).value / series[0].value - 1 : null;
  const row = (ic, fb, label, v, ref, fmt, better, max, sub = ref != null ? `${co?.short || ""} ${fmt(ref)}` : "") => `
    <div class="cv-stat">
      <div class="cv-stat-top"><span class="sl">${icon(ic, fb, { size: 14 })}${esc(label)}</span>
        <span class="sv"><b>${v == null ? "–" : fmt(v)}</b>${sub ? `<small>${sub}</small>` : ""}</span></div>
      ${meter(v, ref, max ?? Math.max(v || 0, ref || 0) * 1.35, better)}
    </div>`;
  const coPc = co && co.population ? co.gdp / co.population : null;
  const coDens = co && co.area_km2 ? co.population / co.area_km2 : null;
  const bupc = c.built_km2 && c.population ? (c.built_km2 * 1e6) / c.population : null;
  const multi = m.tiles.length > 1;
  const tilesNote = multi
    ? tr(`지도에서 도시권의 각 육각형에는 <b>≈ 주민 수</b>(GHS-POP 인구 밀도 × 땅 넓이, 추정)와 <b>주된 토지 이용</b>(땅 중 비율)이 붙습니다${m.residentsSum > 0
      ? `. ${m.tiles.length}개 육각형을 합치면 약 ${compact(m.residentsSum)}명입니다(육각형에는 도시권 밖의 농촌도 들어간다)` : ""}.`,
    `On the map, each hex of the metro area is tagged with <b>≈ residents</b> (GHS-POP population density × land area, an estimate) and the <b>main land use</b> (share of the land)${m.residentsSum > 0
      ? `. The ${m.tiles.length} hexes add up to about ${compact(m.residentsSum)} people (hexes also cover rural land outside the metro area)` : ""}.`)
    : tr(`이 도시는 육각형 하나(약 ${compact(m.hexArea)} km²) 안에 들어갑니다.`, `This city fits inside a single hex (about ${compact(m.hexArea)} km²).`);
  return `
  <section class="cv-sec" id="cv-citizens" data-sec="citizens" aria-labelledby="cv-h-citizens">
    <h3 id="cv-h-citizens">${icon("pop", "👥", { size: 15 })}${tr("시민", "Citizens")}</h3>
    <div class="cv-citizens" data-citizens>${citizensHtml(m, undefined)}</div>
    <h4 class="cv-h4">${tr("인구", "Population")}</h4>
    <div class="cv-card">
      <div class="cv-card-h"><span>${tr("인구", "Population")} ${series.length ? `${series[0].year}–${series.at(-1).year}` : ""}</span>${
        ch != null ? `<span class="${ch >= 0 ? "good" : "bad"}">${signed(ch)}</span>` : ""}</div>
      ${sparkline(series, { fmt: (v) => popShort(v), title: tr(`${c.name}의 연도별 인구`, `Population of ${c.name} by year`) })}
      <p class="cv-note">${tr("UN 세계도시화전망 2025 (도시화 정도 기준, 오늘의 도시 경계). 2020년대 값은 UN의 추계다.", "UN World Urbanization Prospects 2025 (degree-of-urbanisation basis, today's city boundaries). Values for the 2020s are UN estimates.")}${
        c.plausibility && c.plausibility !== "High" ? tr(` UN은 이 도시 인구의 신뢰도를 '${c.plausibility === "Low" ? "낮음" : "보통"}'으로 표시했다.`, ` The UN rates the reliability of this city's population figure as '${c.plausibility === "Low" ? "low" : "medium"}'.`) : ""}</p>
    </div>
    <div class="cv-stats">
      ${row("l-income", "💵", tr("1인당 GDP (PPP, 추정)", "GDP per person (PPP, est.)"), c.gdp_per_capita, coPc, money, "high")}
      ${row("l-people", "👥", tr("인구 밀도 (도시 면적 기준)", "Population density (by urban area)"), c.density, coDens, (x) => tr(`${int(x)}명/km²`, `${int(x)}/km²`), null, Math.max(c.density || 0, 1) * 1.2)}
      ${row("l-developed", "🏗️", tr("도시 면적", "Urban area"), c.area_km2, null, (x) => `${int(x)} km²`, null, (c.area_km2 || 1) * 1.2, "")}
      ${row(null, "🏠", tr("1인당 건물이 덮은 땅", "Built-up land per person"), bupc, null, (x) => `${x.toFixed(0)} m²`, null, 120, tr("건물 면적(UN) ÷ 인구", "UN built-up area ÷ population"))}
    </div>
    <div class="cv-legend-tiles">${tileLegend(m)}<p>${tilesNote}</p></div>
  </section>`;
}

function tileLegend(m) {
  const counts = new Map();
  for (const t of m.tiles) if (t.land) counts.set(t.land.key, (counts.get(t.land.key) || 0) + 1);
  return `<div class="cv-tl">${LAND.filter((g) => counts.has(g.key)).map((g) =>
    `<span class="cv-tl-i"><i style="background:${esc(m.landColor(g.key))}"></i>${esc(g.label)} <small>${counts.get(g.key)}</small></span>`).join("")}</div>`;
}

export function countiesTable() {
  return "";
}

// --- districts -----------------------------------------------------------------------------------------------------
function districts(m) {
  return `
  <section class="cv-sec" id="cv-districts" data-sec="districts" aria-labelledby="cv-h-districts">
    <h3 id="cv-h-districts">${icon("l-developed", "🏙", { size: 15 })}${tr("지구", "Districts")}</h3>
    <div data-districts>${districtsHtml(m, undefined, null)}</div>
  </section>`;
}

// --- economy -------------------------------------------------------------------------------------------------------
function economy(m) {
  const c = m.city, nat = m.nation;
  const co = countryOf(m);
  const r = c.ranks || {};
  const cities = m.cityList;
  const perCap = c.gdp != null && c.population ? c.gdp / c.population : null;
  const coPerCap = co && co.population ? co.gdp / co.population : null;
  const yields = nat.yields.map((y) => {
    const v = c.yields?.[y.key];
    const rk = r[y.key];
    return `<div class="cv-yield" style="--yc:${esc(y.color)}" title="${esc(y.label)}: ${esc(y.description || "")}">
      <div class="ico">${glyph(y, 20)}</div><div class="val">${yieldValue(y, v)}</div>
      <div class="lbl">${esc(y.key === "gold" ? "GDP" : y.label)}</div>
      ${rk != null ? `<div class="rk">${tr(`${rk}위`, `#${rk}`)} <small>/ ${countOf(cities, y.key)}</small></div>` : ""}</div>`;
  }).join("");
  const gi = m.gdpInds;
  const maxShare = gi.length ? Math.max(...gi.map((d) => Math.max(d.share, d.natShare))) : 1;
  const gdpRow = (d) => `<div class="cv-ind" title="${esc(nat.industries?.[d.key] || d.label)}: ${money(d.value)} (${tr(`도시 GDP의 ${pct(d.share)}; ${esc(co?.short || "나라")} ${pct(d.natShare)}`, `${pct(d.share)} of city GDP; ${esc(co?.short || "country")} ${pct(d.natShare)}`)})">
      <span class="cv-ind-ic" style="--bg:${esc(d.color)}">${icon(d.icon, "•", { size: 13 })}</span>
      <span class="cv-ind-n">${esc(nat.industries?.[d.key] || d.short)}${lqBadge(d.lq, co?.short)}</span>
      <span class="cv-ind-v">≈${money(d.value)} <small>${pct(d.share, 0)}</small></span>
      ${bar(d.share / maxShare, d.lq != null && d.lq >= 1.25 ? "#9fd76a" : "#c9a45c", d.natShare / maxShare)}
    </div>`;
  return `
  <section class="cv-sec" id="cv-economy" data-sec="economy" aria-labelledby="cv-h-economy">
    <h3 id="cv-h-economy">${icon("y-gold", "💰", { size: 15 })}${tr("경제", "Economy")}</h3>
    <div class="cv-gdp">
      <div><span class="lbl">≈ GDP${c.gdp_year ? ` (${c.gdp_year})` : ""}</span><b>${money(c.gdp)}</b>${r.gdp != null ? `<small>${tr(`${r.gdp}위`, `#${r.gdp}`)} / ${countOf(cities, "gdp")}</small>` : ""}</div>
      <div><span class="lbl">${tr("1인당 GDP", "GDP per person")}</span><b>${money(perCap)}</b>${
        coPerCap ? `<small class="${perCap >= coPerCap ? "good" : "bad"}">${esc(co.short)} ${money(coPerCap)}</small>` : ""}</div>
      <div><span class="lbl">${tr(`${esc(co?.short || "나라")} GDP 중`, `Share of ${esc(co?.short || "country")} GDP`)}</span><b>${c.gdp != null && co?.gdp ? pct(c.gdp / co.gdp, 1) : "–"}</b><small>${tr(`인구의 ${co?.population ? pct(c.population / co.population, 1) : "–"}`, `${co?.population ? pct(c.population / co.population, 1) : "–"} of its people`)}</small></div>
    </div>
    <h4 class="cv-h4">${tr("산출량", "Yields")} <span class="muted">${tr("도시 가운데 순위", "rank among cities")}</span></h4>
    <div class="cv-yields">${yields}</div>
    <h4 class="cv-h4">${tr("산업 구조", "Industry mix")} <span class="muted">${tr(`눈금 = ${esc(co?.short || "나라")} 전체 비중`, `tick = overall share of ${esc(co?.short || "the country")}`)}</span></h4>
    ${gi.length ? `<div class="cv-inds">${gi.map(gdpRow).join("")}</div>` : `<p class="muted cv-note">${tr("산업별 자료가 없습니다", "No industry data")}${c.country === "PRK" ? tr(" (북한은 공표하지 않는다)", " (North Korea does not publish it)") : ""}.</p>`}
    <p class="cv-note">${tr(`GDP는 구매력평가(PPP) 국제달러, Kummu 외 2025의 격자 GDP로 낸 추정치(도시 면적 안의 1인당 GDP × UN 인구). 산업 비중은 그 성·도의 값(${esc(c.sector_source || "")})이라, 같은 성·도의 도시는 같은 비중을 갖는다. ×N = 그 나라 전체 비중과 비교.`, `GDP is in purchasing power parity (PPP) international dollars, estimated from the gridded GDP of Kummu et al. 2025 (GDP per person inside the urban area × UN population). Industry shares are the province's values (${esc(c.sector_source || "")}), so cities in the same province share the same mix. ×N = compared with the share for the whole country.`)}</p>
  </section>`;
}

// --- resources -----------------------------------------------------------------------------------------------------
function resources(m) {
  const list = m.sites.map((s, k) => {
    const t = s.type;
    const val = resourceValue(s.item, t, compact);
    return `<button type="button" class="cv-site" data-site="${k}" title="${esc(tr(`${s.item.name}(으)로 이동`, `Go to ${s.item.name}`))}">
      <span class="cv-med" style="--bg:${esc(t?.color || "#3a4a5e")}">${glyph(t, 16)}</span>
      <span class="cv-site-t"><b>${esc(s.item.name)}</b><small>${esc(t?.name || s.item.type)}${s.item.state ? ` · ${esc(s.item.state)}` : ""}</small>
        ${s.item.detail ? `<small class="cv-site-d">${esc(s.item.detail)}</small>` : ""}</span>
      <span class="cv-site-v">${esc(val)}<i aria-hidden="true">›</i></span>
    </button>`;
  }).join("");
  const mw = m.sites.filter((s) => s.type?.unit === "MW").reduce((a, s) => a + (s.item.value || 0), 0);
  const summary = m.sites.length
    ? `<p class="cv-lead">${tr(`지도에 그린 곳 ${m.sites.length}곳${
      mw ? ` · 발전 설비 ${mw >= 1000 ? `${(mw / 1000).toFixed(1)} GW` : `${Math.round(mw)} MW`}` : ""}. 누르면 그곳으로 날아갑니다.`, `${m.sites.length} ${m.sites.length === 1 ? "place" : "places"} on the map${
      mw ? ` · generating capacity ${mw >= 1000 ? `${(mw / 1000).toFixed(1)} GW` : `${Math.round(mw)} MW`}` : ""}. Click one to fly there.`)}</p>`
    : `<p class="muted cv-note">${tr("이 도시권에는 지도에 그린 자원이 없습니다. 큰 시설만 그립니다(유형마다 기준이 있다).", "No resources are drawn on the map for this metro area. Only large facilities are drawn (each type has its own threshold).")}</p>`;
  return `
  <section class="cv-sec" id="cv-resources" data-sec="resources" aria-labelledby="cv-h-resources">
    <h3 id="cv-h-resources">${icon("resources", "⛏️", { size: 15 })}${tr("자원", "Resources")}</h3>
    ${summary}
    <div class="cv-sites">${list}</div>
    ${m.sites.length ? `<p class="cv-note">${tr("도시권 육각형 안의 시설만. 그 도시의 전체 설비용량이 아니다.", "Only facilities inside the metro hexes, not the city's total capacity.")}</p>` : ""}
  </section>`;
}

// --- compare -------------------------------------------------------------------------------------------------------
const COMPARE = {
  size: [
    [tr("인구", "Population"), (c) => c.population, (v) => popShort(v)],
    [tr("1인당 GDP", "GDP / person"), (c) => (c.gdp != null && c.population ? c.gdp / c.population : null), money],
    [tr("밀도", "Density"), (c) => c.density, (v) => (v == null ? "–" : int(v))],
    [tr("성장", "Growth"), (c) => (Number.isFinite(c.growth) ? c.growth : null), (v) => signed(v)],
  ],
  culture: [
    [tr("과학", "Science"), (c) => c.yields?.science, (v) => (v == null ? "–" : int(v))],
    [tr("문화", "Culture"), (c) => c.yields?.culture, (v) => (v == null ? "–" : int(v))],
    [tr("면적", "Area"), (c) => c.area_km2, (v) => (v == null ? "–" : `${int(v)}`)],
    ["GDP", (c) => c.gdp, money],
  ],
};

export function compareTable(m, set = "size") {
  const rows = [m.city, ...m.peers];
  const cols = COMPARE[set] || COMPARE.size;
  const max = cols.map(([, f]) => Math.max(...rows.map((c) => Math.abs(f(c) ?? 0))) || 1);
  const CO = Object.fromEntries((m.nation.countries || []).map((c) => [c.iso3, c.short]));
  return `<div class="cv-cmp" role="table" aria-label="${esc(tr(`${m.city.name}와 비슷한 도시`, `Cities similar to ${m.city.name}`))}">
    <div class="cv-cmp-r cv-cmp-h" role="row"><span role="columnheader">${tr("도시", "City")}</span>${cols.map(([l]) => `<span role="columnheader">${esc(l)}</span>`).join("")}</div>
    ${rows.map((c, k) => `<div class="cv-cmp-r${k === 0 ? " me" : ""}" role="row">
      <span role="cell">${k === 0 ? `<b class="cv-cmp-n">${esc(c.name)}</b>` : `<button type="button" class="cv-cmp-n" data-peer="${esc(c.id)}" title="${esc(tr(`${c.full || c.name} 도시 화면 열기`, `Open the city screen for ${c.full || c.name}`))}">${esc(c.name)}</button>`}<small>${esc(CO[c.country] || "")}</small></span>
      ${cols.map(([, f, fmt], j) => {
        const v = f(c);
        const col = v != null && v < 0 ? "#f08a6a" : k === 0 ? "#ecd08e" : "#8fa6bd";
        return `<span role="cell"><em>${v == null ? "–" : esc(fmt(v))}</em>${bar(v == null ? 0 : Math.abs(v) / max[j], col)}</span>`;
      }).join("")}
    </div>`).join("")}
  </div>`;
}

function compare(m) {
  return `
  <section class="cv-sec" id="cv-compare" data-sec="compare" aria-labelledby="cv-h-compare">
    <h3 id="cv-h-compare">${icon("layers", "⚖️", { size: 15 })}${tr("비교", "Compare")}</h3>
    <p class="cv-lead">${tr(`인구가 가장 비슷한 도시 ${m.peers.length}곳 (${esc(REGION_TEXT.group)} 전체). 누르면 열립니다.`, `The ${m.peers.length} cities closest in population (across ${esc(REGION_TEXT.group)}). Click one to open it.`)}</p>
    <div class="cv-seg" role="group" aria-label="${tr("지표", "Metric")}">
      <button type="button" data-set="size" aria-pressed="true">${tr("크기와 부", "Size &amp; wealth")}</button>
      <button type="button" data-set="culture" aria-pressed="false">${tr("과학·문화", "Science &amp; culture")}</button>
    </div>
    <div data-compare>${compareTable(m, "size")}</div>
  </section>`;
}

function footer(m) {
  return `<div class="cv-foot">${tr(`출처: UN WUP 2025(인구·면적), Kummu 외 2025(GDP), DOSE·세계은행(산업 비중), GHS-POP 2025(육각형 인구),
    위키데이터(대학·박물관·광산), WRI(발전소), Natural Earth. 순위는 지도의 도시 ${m.cityList.length}곳 가운데.`, `Sources: UN WUP 2025 (population, area), Kummu et al. 2025 (GDP), DOSE and World Bank (industry shares), GHS-POP 2025 (hex population),
    Wikidata (universities, museums, mines), WRI (power plants), Natural Earth. Ranks are among all ${m.cityList.length} cities on the map.`)}
    <a href="#" data-pedia>${tr("연감 ›", "Almanac ›")}</a></div>`;
}

/**
 * Scrolls the dock to a section (its tab id, e.g. "districts"). Citizens and districts arrive later and change the
 * heights above, so the section is re-aligned as they do, for up to 4 s or until the user scrolls themselves.
 */
export function goToSection(el, id) {
  const sec = el?.querySelector(`[data-sec="${id}"]`);
  if (!sec) return false;
  const align = () => {
    const nav = el.querySelector(".cv-tabs");
    el.scrollTop = Math.max(0, sec.offsetTop - (nav?.offsetHeight || 0) - 4);
    el.onscroll?.();
  };
  align();
  let ro = null;
  const stop = () => {
    ro?.disconnect();
    ro = null;
    for (const t of ["wheel", "touchstart", "keydown", "pointerdown"]) el.removeEventListener(t, stop);
  };
  for (const t of ["wheel", "touchstart", "keydown", "pointerdown"]) el.addEventListener(t, stop, { passive: true });
  if (typeof ResizeObserver === "function") {
    ro = new ResizeObserver(() => { if (sec.isConnected) align(); else stop(); });
    for (const c of el.children) ro.observe(c);
  }
  setTimeout(stop, 4000);
  return true;
}

/**
 * Fill the dock. handlers: {onClose, onState(idx), onPeer(id), onSite(site), onSiteHover(site|null), onPedia,
 * loadCounties(), loadData(name) → Promise<data|null>, onDistricts(list)}.
 */
export function render(el, m, h) {
  el.classList.add("cv-dock");
  el.style.setProperty("--sc", css(m.stateRGB));
  el.innerHTML = header(m) + citizens(m) + districts(m) + economy(m) + resources(m) + compare(m) + footer(m);
  el.scrollTop = 0;

  el.querySelector("[data-close]").onclick = () => h.onClose();
  el.querySelectorAll("[data-state]").forEach((b) => (b.onclick = () => h.onState(+b.dataset.state)));
  el.querySelector("[data-pedia]").onclick = (e) => { e.preventDefault(); h.onPedia(); };

  el.querySelectorAll("[data-site]").forEach((b) => {
    const s = m.sites[+b.dataset.site];
    b.onclick = () => h.onSite(s);
    b.onmouseenter = b.onfocus = () => h.onSiteHover(s);
    b.onmouseleave = b.onblur = () => h.onSiteHover(null);
  });

  const cmp = el.querySelector("[data-compare]");
  el.querySelectorAll("[data-set]").forEach((b) => (b.onclick = () => {
    el.querySelectorAll("[data-set]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    cmp.innerHTML = compareTable(m, b.dataset.set);
  }));
  cmp.addEventListener("click", (e) => {
    const b = e.target.closest("[data-peer]");
    if (b) h.onPeer(b.dataset.peer);
  });

  const nav = el.querySelector(".cv-tabs");
  const tabs = [...el.querySelectorAll("[data-tab]")];
  const secs = tabs.map((t) => el.querySelector(`[data-sec="${t.dataset.tab}"]`));
  tabs.forEach((t, k) => (t.onclick = () => {
    const top = secs[k].offsetTop - nav.offsetHeight - 4;
    el.scrollTo({ top, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }));
  const spy = () => {
    const y = el.scrollTop + nav.offsetHeight + 24;
    let k = 0;
    secs.forEach((s, j) => { if (s.offsetTop <= y) k = j; });
    if (el.scrollTop + el.clientHeight >= el.scrollHeight - 4) k = secs.length - 1;
    tabs.forEach((t, j) => t.classList.toggle("on", j === k));
  };
  el.onscroll = spy;
  spy();

  const czHost = el.querySelector("[data-citizens]");
  Promise.resolve(h.loadData?.("citizens")).then((data) => {
    if (!czHost.isConnected) return;
    czHost.innerHTML = citizensHtml(m, data ?? null);
    mountCitizens(czHost, m, data);
  }, () => { if (czHost.isConnected) czHost.innerHTML = citizensHtml(m, null); });
  const dHost = el.querySelector("[data-districts]");
  const typeSlot = el.querySelector("[data-ctype]");
  Promise.all([h.loadData?.("districts"), Promise.resolve(h.loadData?.("military")).catch(() => null)]).then(([dd, mil]) => {
    if (!dHost.isConnected) return;
    dHost.innerHTML = districtsHtml(m, dd ?? null, mil ?? null);
    typeSlot.innerHTML = badgeHtml(m, dd ?? null);
    h.onDistricts?.(dd ? cityDistricts(dd, mil, m.city.id) : []);
  }, () => { if (dHost.isConnected) dHost.innerHTML = districtsHtml(m, null, null); });
}
