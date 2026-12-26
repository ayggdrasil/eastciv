// Top-bar reports: click a regional stat (population or a yield) for a Civ-style dropdown with its definition, the
// split by country, and province / city leaderboards.
//
// The first half is pure data (statDefs, buildReport): plain objects from nation.json, states.json, cities.json and
// lenses.json, no DOM, so it is easy to check from the console (`window.__app.reports`). The second half renders.
import { REGION_TEXT } from "../region.js";
import { compact, dollars, esc, int, money, pct } from "../format.js";
import { icon, glyph } from "./icon.js";
import { tr } from "../i18n.js";

export const METRO_MIN = 500000; // cities in growth / per-person rankings
export const BIG_METRO_MIN = 1000000;
const TOP = 8;
// A related map lens for each report (shown only when lenses.json has it).
const LENS_FOR = { population: "density", gold: "gdp_pc", food: "agri_share", production: "industry_share", science: "universities", culture: "museums" };
// The advisor dashboard (ext/advisors) that explores each report further.
const ADVISOR_FOR = {
  population: [{ id: "people", label: tr("인구", "People") }],
  gold: [{ id: "economy", label: tr("경제", "Economy") }],
  food: [{ id: "land", label: tr("땅", "Land") }, { id: "economy", label: tr("경제", "Economy") }],
  production: [{ id: "economy", label: tr("경제", "Economy") }, { id: "energy", label: tr("에너지·자원", "Energy & resources") }],
  science: [{ id: "knowledge", label: tr("지식·문화", "Knowledge & culture") }],
  culture: [{ id: "knowledge", label: tr("지식·문화", "Knowledge & culture") }],
};
const advisorApp = () => (typeof window !== "undefined" && window.__app?.hasMode?.("advisor") ? window.__app : null);

const fin = Number.isFinite;
const ratio = (a, b) => (fin(a) && fin(b) && b > 0 ? a / b : null);
export const signedPct = (g, d = 1) => (fin(g) ? `${g >= 0 ? "+" : "−"}${Math.abs(g * 100).toFixed(d)}%` : "–");

// Counts to three significant figures (leaderboards: 1.12M vs 1.11M rather than 1.1M twice).
export function count3(n) {
  if (!fin(n)) return "–";
  const a = Math.abs(n);
  const sig = (d, unit) => (n / d).toFixed(a / d >= 100 ? 0 : a / d >= 10 ? 1 : 2) + unit;
  if (a >= 1e12) return sig(1e12, "T");
  if (a >= 1e9) return sig(1e9, "B");
  if (a >= 1e6) return sig(1e6, "M");
  if (a >= 1e4) return sig(1e3, "K");
  return int(n);
}

// Formats a value of a stat ("usd" → $, "rate" → %, anything else → compact count).
export function fmtStat(def, v) {
  if (!fin(v)) return "–";
  if (def.unit === "usd") return money(v);
  if (def.unit === "rate") return pct(v);
  return compact(v);
}

// Every top-bar stat in display order: population, then the yields from nation.json.
export function statDefs(nation) {
  const n = nation?.nation || {};
  const yields = (nation?.yields || []).map((y) => ({
    key: y.key, label: y.label, name: y.key === "gold" ? `${y.label} (GDP, PPP)` : y.label, color: y.color, yield: y, unit: y.unit,
    description: y.description || "",
    source: y.key === "gold" ? nation.gdp_vintage || nation.vintage || "" : nation.vintage || "",
    value: y.key === "gold" ? n.gdp ?? n.yields?.gold ?? null : n.yields?.[y.key] ?? null,
  }));
  return [
    {
      key: "population", label: tr("인구", "Population"), name: tr("인구", "Population"), color: "#e8dcc0", iconId: "pop", emoji: "👥", unit: "people",
      description: tr(`2025년 거주 인구: ${REGION_TEXT.group}의 육각형마다 GHS-POP 격자를 더한 값(바다 육각형에 떨어진 사람은 이웃한 육지로 옮겼다).`, `Resident population in 2025: the GHS-POP grid summed over each hex of ${REGION_TEXT.group} (people who fell on a sea hex were moved to the neighboring land).`),
      source: "GHS-POP R2023A (2025)", value: n.population ?? null,
    },
    ...yields,
  ];
}

// Areas the leaderboards rank: provinces (index into states.json = world.json states) and cities.
function areas(states, cities) {
  const st = (Array.isArray(states) ? states : [])
    .map((o, i) => (o && o.population != null ? { kind: "state", ref: i, name: o.name || o.abbr || "?", sub: countryShort(o.country), o } : null))
    .filter(Boolean);
  const metros = (Array.isArray(cities) ? cities : [])
    .filter((c) => c && c.metro !== false)
    .map((c) => ({ kind: "city", ref: c.id, name: c.name, sub: countryShort(c.country), o: c }));
  return { st, metros };
}
let COUNTRY_SHORT = {};
const countryShort = (iso) => COUNTRY_SHORT[iso] || iso || "";

// Top TOP rows by valueOf(o); null values are skipped. opts: {asc, min (population), fmt, exact, subOf}
function rank(list, valueOf, { asc = false, min = 0, fmt = count3, exact = int, subOf = null } = {}) {
  return list
    .filter((r) => !min || (r.o.population ?? 0) >= min)
    .map((r) => ({ r, v: valueOf(r.o) }))
    .filter((x) => fin(x.v))
    .sort((a, b) => (asc ? a.v - b.v : b.v - a.v))
    .slice(0, TOP)
    .map(({ r, v }, i) => ({ rank: i + 1, kind: r.kind, ref: r.ref, name: r.name, sub: subOf ? subOf(r.o) : r.sub, value: v, text: fmt(v), exact: exact ? exact(v) : "" }));
}

// The split by country, as a breakdown group.
function byCountry(nation, valueOf, fmt, subOf = null) {
  const rows = (nation.countries || [])
    .map((c) => ({ c, v: valueOf(c) }))
    .filter((x) => fin(x.v))
    .sort((a, b) => b.v - a.v)
    .map(({ c, v }) => ({ label: c.short, full: c.name, emoji: c.emblem, value: v, text: fmt(v), sub: subOf ? subOf(c, v) : "" }));
  return rows.length ? { title: tr("나라별", "By country"), groups: [{ rows }] } : null;
}

/**
 * The report for one stat, as plain data:
 * {key, def, total, totalText, context: [str], definition, source, breakdown, boards: {modes: [{id, label, hint, states, metros}]}, lens}
 */
export function buildReport(key, { nation, states, cities, lenses } = {}) {
  const def = statDefs(nation).find((d) => d.key === key);
  if (!def) return null;
  COUNTRY_SHORT = Object.fromEntries((nation.countries || []).map((c) => [c.iso3, c.short]));
  const n = nation.nation || {};
  const { st, metros } = areas(states, cities);
  const fmt = (v) => fmtStat(def, v);
  const rep = {
    key, def, total: def.value, totalText: fmt(def.value), context: [], definition: def.description, source: def.source,
    breakdown: null, boards: { note: "", statesNote: "", modes: [] }, lens: null,
  };
  const lensId = LENS_FOR[key];
  const lens = lensId && Array.isArray(lenses) ? lenses.find((l) => l.id === lensId) : null;
  if (lens) rep.lens = { id: lens.id, name: lens.name || lens.id, unit: lens.unit || "", vintage: "" };
  const share = (c, v) => (fin(def.value) && def.value > 0 ? pct(v / def.value) : "");

  if (key === "population") {
    const yrs = n.growth_years;
    if (fin(n.growth)) rep.context.push(tr(`${yrs ? `${yrs[0]}년 이후 ` : ""}${signedPct(n.growth)} (GHSL 추계)`, `${yrs ? `Since ${yrs[0]}: ` : ""}${signedPct(n.growth)} (GHSL estimate)`));
    rep.context.push(tr(`지도의 도시 ${(cities || []).length}곳, 성·도 ${st.length}곳`, `${(cities || []).length} cities and ${st.length} provinces on the map`));
    rep.breakdown = byCountry(nation, (c) => c.population, count3, (c, v) => `${share(c, v)}${c.growth != null ? ` · ${signedPct(c.growth)}` : ""}`);
    const g = (o) => o.growth;
    rep.boards.modes = [
      { id: "abs", label: tr("가장 많은 곳", "Most people"), states: rank(st, (o) => o.population), metros: rank(metros, (o) => o.population) },
      {
        id: "rel", label: tr("가장 빨리 느는 곳", "Fastest growing"), hint: tr(`성·도는 2015→2025년(GHSL), 도시는 2020→2025년(UN WUP). 인구 ${compact(METRO_MIN)} 이상 도시만.`, `Provinces: 2015→2025 (GHSL); cities: 2020→2025 (UN WUP). Only cities of ${compact(METRO_MIN)} or more people.`),
        states: rank(st, g, { fmt: signedPct, exact: (v) => signedPct(v, 2) }), metros: rank(metros, g, { fmt: signedPct, exact: (v) => signedPct(v, 2), min: METRO_MIN }),
      },
      {
        id: "low", label: tr("가장 많이 주는 곳", "Fastest shrinking"), hint: tr("인구 감소가 가장 큰 곳.", "The biggest population declines."),
        states: rank(st, g, { asc: true, fmt: signedPct, exact: (v) => signedPct(v, 2) }), metros: rank(metros, g, { asc: true, fmt: signedPct, exact: (v) => signedPct(v, 2), min: METRO_MIN }),
      },
    ];
    return rep;
  }
  if (key === "gold") {
    const pp = ratio(rep.total, n.population);
    if (pp != null) rep.context.push(tr(`1인당 ${money(pp)} (PPP)`, `${money(pp)} per person (PPP)`));
    if (fin(n.gdp_nominal_usd)) rep.context.push(tr(`명목 GDP ${money(n.gdp_nominal_usd)} (세계은행, 미국 달러)`, `Nominal GDP ${money(n.gdp_nominal_usd)} (World Bank, US dollars)`));
    rep.breakdown = byCountry(nation, (c) => c.gdp, money, (c, v) => `${share(c, v)}${fin(c.gdp_nominal_usd) ? tr(` · 명목 ${money(c.gdp_nominal_usd)}`, ` · nominal ${money(c.gdp_nominal_usd)}`) : ""}`);
    const gdp = (o) => o.gdp ?? o.yields?.gold ?? null;
    const perPerson = (o) => ratio(gdp(o), o.population);
    rep.boards.modes = [
      { id: "abs", label: tr("GDP가 큰 곳", "Largest GDP"), states: rank(st, gdp, { fmt: money, exact: dollars }), metros: rank(metros, gdp, { fmt: money, exact: dollars }) },
      {
        id: "rel", label: tr("1인당", "Per person"), hint: tr(`PPP 달러. 인구 ${compact(METRO_MIN)} 이상 도시만. 도시 GDP는 추정치다.`, `PPP dollars. Only cities of ${compact(METRO_MIN)} or more people. City GDP is an estimate.`),
        states: rank(st, perPerson, { fmt: money, exact: dollars }), metros: rank(metros, perPerson, { fmt: money, exact: dollars, min: METRO_MIN }),
      },
    ];
    return rep;
  }
  const y = (o) => o.yields?.[key];
  if (def.unit === "usd") {
    const sh = ratio(rep.total, n.gdp);
    if (sh != null) rep.context.push(tr(`GDP의 ${pct(sh)}`, `${pct(sh)} of GDP`));
    rep.breakdown = byCountry(nation, (c) => c.yields?.[key], money, (c, v) => (fin(c.gdp) ? tr(`그 나라 GDP의 ${pct(v / c.gdp)}`, `${pct(v / c.gdp)} of that country's GDP`) : ""));
    const rel = (o) => ratio(y(o), o.gdp ?? o.yields?.gold);
    rep.boards.modes = [
      { id: "abs", label: tr("가장 큰 곳", "Largest"), states: rank(st, y, { fmt: money, exact: dollars }), metros: rank(metros, y, { fmt: money, exact: dollars }) },
      {
        id: "rel", label: tr("GDP 중 비중", "Share of GDP"), hint: tr(`그 지역 GDP에서 차지하는 비중. 같은 성·도의 도시는 성·도의 비중을 그대로 쓴다. 인구 ${compact(METRO_MIN)} 이상 도시만.`, `Its share of that area's GDP. Cities in the same province use the province's share as is. Only cities of ${compact(METRO_MIN)} or more people.`),
        states: rank(st, rel, { fmt: (v) => pct(v), exact: (v) => pct(v, 2) }), metros: rank(metros, rel, { fmt: (v) => pct(v), exact: (v) => pct(v, 2), min: METRO_MIN }),
      },
    ];
    return rep;
  }
  // counts (science, culture)
  const pm = ratio(rep.total, n.population);
  if (pm != null) rep.context.push(tr(`100만 명당 ${(pm * 1e6).toFixed(1)}곳`, `${(pm * 1e6).toFixed(1)} per million people`));
  rep.breakdown = byCountry(nation, (c) => c.yields?.[key], count3, (c, v) => (fin(c.population) && c.population > 0 ? tr(`100만 명당 ${((v / c.population) * 1e6).toFixed(1)}`, `${((v / c.population) * 1e6).toFixed(1)} per million`) : ""));
  const perM = (o) => (fin(y(o)) && o.population > 0 ? (y(o) / o.population) * 1e6 : null);
  rep.boards.modes = [
    { id: "abs", label: tr("가장 많은 곳", "Most"), states: rank(st, y), metros: rank(metros, y) },
    {
      id: "rel", label: tr("100만 명당", "Per million people"), hint: tr(`인구 ${compact(METRO_MIN)} 이상 도시만. 위키데이터의 충실도는 나라마다 다르다.`, `Only cities of ${compact(METRO_MIN)} or more people. Wikidata coverage varies from country to country.`),
      states: rank(st, perM, { fmt: (v) => v.toFixed(1), exact: (v) => v.toFixed(2) }), metros: rank(metros, perM, { fmt: (v) => v.toFixed(1), exact: (v) => v.toFixed(2), min: METRO_MIN }),
    },
  ];
  return rep;
}

// ---------------------------------------------------------------------------------------------------------------
// DOM

const defIcon = (def, size) => (def.yield ? glyph(def.yield, size) : icon(def.iconId, def.emoji, { size }));

function barsHtml(bd, expanded) {
  const all = bd.groups.flatMap((g) => g.rows);
  const max = Math.max(0, ...all.map((r) => Math.abs(r.value)));
  let shown = 0;
  const limit = bd.collapseAfter && !expanded ? bd.collapseAfter : Infinity;
  const groups = bd.groups
    .map((g) => {
      const rows = g.rows
        .filter(() => shown++ < limit)
        .map((r) => {
          const w = max > 0 ? (Math.abs(r.value) / max) * 100 : 0;
          const ic = r.iconId || r.emoji ? `<span class="yr-bic" aria-hidden="true">${icon(r.iconId, r.emoji, { size: 15 })}</span>` : "";
          const tip = [r.full || r.label, r.sub, r.text].filter(Boolean).join(" · ");
          return `<div class="yr-bar${r.strong ? " strong" : ""}${ic ? "" : " noic"}" title="${esc(tip)}">
            ${ic}<span class="yr-bl">${esc(r.label)}${r.sub ? ` <span class="muted">${esc(r.sub)}</span>` : ""}</span>
            <span class="yr-bv${r.tone ? " " + r.tone : ""}">${esc(r.text)}</span>
            <span class="yr-track"><i class="${r.tone || ""}" style="width:${w.toFixed(1)}%"></i></span></div>`;
        })
        .join("");
      if (!rows) return "";
      return `${g.title ? `<h4>${esc(g.title)}</h4>` : ""}${rows}`;
    })
    .join("");
  const more = bd.collapseAfter && all.length > bd.collapseAfter
    ? `<button class="yr-more" data-more aria-expanded="${expanded}">${expanded ? tr("접기", "Show less") : tr(`${all.length}개 모두 보기`, `Show all ${all.length}`)}</button>` : "";
  return groups + more;
}

function boardHtml(rows) {
  if (!rows?.length) return `<p class="muted yr-empty">${tr("자료 없음.", "No data.")}</p>`;
  const max = Math.max(0, ...rows.map((r) => Math.abs(r.value)));
  return `<ol class="yr-list">${rows
    .map((r) => {
      const w = max > 0 ? (Math.abs(r.value) / max) * 100 : 0;
      const tip = `${tr(`${r.name} 열기`, `Open ${r.name}`)}${r.exact && r.exact !== r.text ? ` (${r.exact})` : ""}`;
      return `<li><button class="yr-row" data-kind="${r.kind}" data-ref="${esc(r.ref)}" title="${esc(tip)}">
        <span class="yr-rk">${r.rank}</span>
        <span class="yr-nm">${esc(r.name)}${r.sub ? ` <span class="muted">${esc(r.sub)}</span>` : ""}</span>
        <span class="yr-v">${esc(r.text)}</span>
        <span class="yr-track"><i style="width:${w.toFixed(1)}%"></i></span></button></li>`;
    })
    .join("")}</ol>`;
}

/**
 * Wire the top-bar buttons (rendered by topbar.js with data-report="<key>") to the dropdown #yield-report.
 * opts: {nation, states, cities, lenses (array), lensVintage, whenReady(fn) (runs fn once states and cities are filled
 * in), onState(index), onCity(city), onLens(lensId)}
 */
export function initYieldReports(opts) {
  const bar = document.getElementById("yields");
  const pop = document.getElementById("yield-report");
  const none = { open() {}, close() {}, toggle() {}, get isOpen() { return false; }, build: () => null };
  if (!bar || !pop) return none;
  const data = { nation: opts.nation, states: opts.states, cities: opts.cities, lenses: opts.lenses, lensVintage: opts.lensVintage };
  const cityById = new Map((opts.cities || []).map((c) => [String(c.id), c]));
  const cache = new Map();
  const build = (key) => {
    if (!cache.has(key)) cache.set(key, buildReport(key, data));
    return cache.get(key);
  };
  let current = null; // {key, btn, rep}
  let tab = "states"; // remembered across reports; render() falls back to "metros" without state rankings
  let mode = "abs";
  let expanded = false;

  const buttons = () => [...bar.querySelectorAll("[data-report]")];
  const isMobile = () => matchMedia("(max-width: 700px)").matches;

  function position() {
    if (!current) return;
    const top = document.getElementById("topbar")?.getBoundingClientRect().bottom ?? 40;
    pop.style.top = Math.round(top) + (isMobile() ? 0 : 6) + "px";
    if (isMobile()) {
      pop.style.left = "";
      return;
    }
    const r = current.btn.getBoundingClientRect();
    const w = pop.offsetWidth || 440;
    const left = Math.max(8, Math.min(innerWidth - w - 8, r.left - 14));
    pop.style.left = Math.round(left) + "px";
  }

  function render() {
    const { rep } = current;
    const def = rep.def;
    const modes = rep.boards.modes;
    if (!modes.some((m) => m.id === mode)) mode = modes[0]?.id || "abs";
    const m = modes.find((x) => x.id === mode);
    const hasStates = modes.some((x) => x.states.length), hasMetros = modes.some((x) => x.metros.length);
    if (tab === "states" && !hasStates && hasMetros) tab = "metros";
    pop.style.setProperty("--yc", def.color || "var(--gold-bright)");
    pop.innerHTML = `
      <div class="yr-head">
        <span class="yr-ic" style="color:${esc(def.color)}">${defIcon(def, 26)}</span>
        <div class="yr-titles"><div class="yr-kind">${tr("전체 보고서", "Full report")}</div><h2 id="yr-title">${esc(def.name)}</h2></div>
        <button class="icon-btn yr-close" aria-label="${tr("보고서 닫기 (Esc)", "Close report (Esc)")}" title="${tr("닫기 (Esc)", "Close (Esc)")}">${icon("close", "✕", { size: 12 })}</button>
      </div>
      <div class="yr-total"><b style="color:${esc(def.color)}">${esc(rep.totalText)}</b>
        ${rep.context.length ? `<ul class="yr-ctx">${rep.context.map((c) => `<li>${esc(c)}</li>`).join("")}</ul>` : ""}</div>
      ${rep.definition ? `<p class="yr-def">${esc(rep.definition)}</p>` : ""}
      ${rep.source ? `<div class="yr-src">${tr("출처", "Source")}: ${esc(rep.source)}</div>` : ""}
      ${rep.breakdown ? `<section class="yr-sec"><h3>${esc(rep.breakdown.title)}</h3>
        ${rep.breakdown.note ? `<p class="yr-note">${esc(rep.breakdown.note)}</p>` : ""}
        <div class="yr-bars">${barsHtml(rep.breakdown, expanded)}</div></section>` : ""}
      ${modes.length ? `<section class="yr-sec"><h3>${tr("순위", "Rankings")}</h3>
        <div class="yr-controls">
          <div class="yr-tabs" role="tablist" aria-label="${tr("구역", "Area")}">
            <button role="tab" id="yr-tab-states" data-tab="states" aria-controls="yr-board" aria-selected="${tab === "states"}" tabindex="${tab === "states" ? 0 : -1}" ${hasStates ? "" : "disabled"}>${tr("성·도", "Provinces")}</button>
            <button role="tab" id="yr-tab-metros" data-tab="metros" aria-controls="yr-board" aria-selected="${tab === "metros"}" tabindex="${tab === "metros" ? 0 : -1}" ${hasMetros ? "" : "disabled"}>${tr("도시", "Cities")}</button>
          </div>
          ${modes.length > 1 ? `<div class="yr-modes" role="group" aria-label="${tr("순위 기준", "Rank by")}">${modes
            .map((x) => `<button data-mode="${x.id}" aria-pressed="${x.id === mode}">${esc(x.label)}</button>`).join("")}</div>` : ""}
        </div>
        <p class="yr-note yr-hint">${esc(hintText(m))}</p>
        <div id="yr-board" role="tabpanel" aria-labelledby="yr-tab-${tab}">${boardHtml(m?.[tab])}</div></section>` : ""}
      ${rep.lens ? `<div class="yr-foot"><p class="yr-note yr-lens-note">${tr("이 합계와 관련된 다른 지표", "Another measure related to this total")}: ${esc(rep.lens.unit || rep.lens.name)}${rep.lens.vintage ? ` (${esc(rep.lens.vintage)})` : ""}.</p>
        <button class="btn yr-lens" data-lens="${esc(rep.lens.id)}">${icon("layers", "🗺️", { size: 14 })}${tr(`관련 지도: ${esc(rep.lens.name)} 렌즈`, `Related map: ${esc(rep.lens.name)} lens`)}</button></div>` : ""}
      ${advisorButtons(rep.key)}`;
  }

  // "Open advisor" buttons (ext/advisors): a full dashboard on the report's subject.
  function advisorButtons(key) {
    const list = advisorApp() ? ADVISOR_FOR[key] || [] : [];
    if (!list.length) return "";
    return `<div class="yr-foot yr-adv">${list.map((a) => `<button class="btn yr-advisor" data-advisor="${esc(a.id)}"${a.industry ? ` data-industry="${esc(a.industry)}"` : ""}
      title="${esc(tr(`${a.label} 고문 열기: 차트·표·지도가 서로 이어진 대시보드`, `Open the ${a.label} advisor: a dashboard of linked charts, tables and maps`))}">${icon("g-people", "👥", { size: 14 })}${tr("고문", "Advisor")}: ${esc(a.label)}</button>`).join("")}</div>`;
  }

  // The ranking's hint, plus (on the States tab) which states are ranked.
  function hintText(m) {
    const parts = [m?.hint || ""];
    if (tab === "states" && current.rep.boards.statesNote) parts.push(current.rep.boards.statesNote);
    return parts.filter(Boolean).join(" ");
  }

  // Re-render the leaderboard only (keeps focus on the control that changed it).
  function renderBoard() {
    const m = current.rep.boards.modes.find((x) => x.id === mode);
    pop.querySelectorAll("[data-tab]").forEach((b) => {
      const on = b.dataset.tab === tab;
      b.setAttribute("aria-selected", String(on));
      b.tabIndex = on ? 0 : -1;
    });
    pop.querySelectorAll("[data-mode]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.mode === mode)));
    const hint = pop.querySelector(".yr-hint");
    if (hint) hint.textContent = hintText(m);
    const board = pop.querySelector("#yr-board");
    if (board) {
      board.setAttribute("aria-labelledby", `yr-tab-${tab}`);
      board.innerHTML = boardHtml(m?.[tab]);
    }
  }

  function open(key, btn) {
    const rep = build(key);
    if (!rep) return;
    if (current && current.btn !== btn) current.btn.setAttribute("aria-expanded", "false");
    if (!current || current.key !== key) {
      expanded = false;
      mode = "abs"; // each report opens on its main ranking; the States / Metros tab is remembered
    }
    current = { key, btn, rep };
    for (const b of buttons()) b.classList.toggle("open", b === btn);
    btn.setAttribute("aria-expanded", "true");
    pop.setAttribute("aria-labelledby", "yr-title");
    render();
    pop.hidden = false;
    pop.scrollTop = 0;
    position();
    // Keep the anchor visible when the bar has scrolled (narrow screens).
    btn.scrollIntoView?.({ block: "nearest", inline: "nearest" });
    pop.focus({ preventScroll: true });
  }

  function close(restoreFocus = true) {
    if (!current) return;
    const { btn } = current;
    btn.setAttribute("aria-expanded", "false");
    btn.classList.remove("open");
    current = null;
    pop.hidden = true;
    pop.innerHTML = "";
    if (restoreFocus && document.contains(btn)) btn.focus();
  }

  bar.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-report]");
    if (!btn) return;
    if (current?.btn === btn) close();
    else opts.whenReady(() => open(btn.dataset.report, btn));
  });

  pop.addEventListener("click", (e) => {
    const t = e.target.closest("button");
    if (!t || !current) return;
    if (t.classList.contains("yr-close")) return close();
    if (t.dataset.tab) {
      tab = t.dataset.tab;
      return renderBoard();
    }
    if (t.dataset.mode) {
      mode = t.dataset.mode;
      return renderBoard();
    }
    if (t.hasAttribute("data-more")) {
      expanded = !expanded;
      const bars = pop.querySelector(".yr-bars");
      if (bars) bars.innerHTML = barsHtml(current.rep.breakdown, expanded);
      pop.querySelector("[data-more]")?.focus();
      return;
    }
    if (t.dataset.advisor) {
      const app = advisorApp();
      const params = { id: t.dataset.advisor, ...(t.dataset.industry ? { industry: t.dataset.industry } : {}) };
      close(false);
      return app?.setMode("advisor", params);
    }
    if (t.dataset.lens) {
      const id = t.dataset.lens;
      close();
      return opts.onLens?.(id);
    }
    if (t.dataset.kind === "state") {
      close(false);
      return opts.onState?.(Number(t.dataset.ref));
    }
    if (t.dataset.kind === "city") {
      const city = cityById.get(t.dataset.ref);
      if (!city) return close();
      close(false);
      return opts.onCity?.(city);
    }
  });

  // The report is a non-modal popover that logically follows its stat button: Shift+Tab from its first control
  // goes back to the button, Tab past its last control closes it and moves on to whatever follows the button.
  const FOCUSABLE = "button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex='-1'])";
  const visible = (el) => el.getClientRects().length > 0 && !el.closest("[hidden]");
  pop.addEventListener("keydown", (e) => {
    if (e.key !== "Tab" || e.altKey || e.ctrlKey || e.metaKey || !current) return;
    const inside = [...pop.querySelectorAll(FOCUSABLE)].filter(visible);
    const first = inside[0], last = inside.at(-1);
    if (e.shiftKey && (e.target === pop || e.target === first)) {
      e.preventDefault();
      current.btn.focus();
    } else if (!e.shiftKey && (e.target === last || !inside.length)) {
      const all = [...document.querySelectorAll(FOCUSABLE)].filter((el) => visible(el) && !pop.contains(el));
      const next = all[all.indexOf(current.btn) + 1];
      e.preventDefault();
      close(!next);
      next?.focus();
    }
  });
  // From the button, Tab goes into the open report rather than to the next stat.
  bar.addEventListener("keydown", (e) => {
    if (e.key !== "Tab" || e.shiftKey || e.altKey || e.ctrlKey || e.metaKey || !current || e.target !== current.btn) return;
    const first = [...pop.querySelectorAll(FOCUSABLE)].find(visible);
    if (!first) return;
    e.preventDefault();
    first.focus();
  });
  // Focus moving anywhere else (search via "/" or Cmd+K, the share button, Tab elsewhere) closes the report, so
  // only one popover is ever open.
  document.addEventListener("focusin", (e) => {
    if (current && !pop.contains(e.target) && e.target !== current.btn) close(false);
  });

  // Tabs: arrow keys move between them (WAI-ARIA tabs pattern).
  pop.addEventListener("keydown", (e) => {
    const t = e.target.closest?.("[role=tab]");
    if (!t || !["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)) return;
    const tabs = [...pop.querySelectorAll("[role=tab]:not([disabled])")];
    let i = tabs.indexOf(t);
    if (i < 0 || tabs.length < 2) return;
    i = e.key === "Home" ? 0 : e.key === "End" ? tabs.length - 1 : (i + (e.key === "ArrowRight" ? 1 : -1) + tabs.length) % tabs.length;
    e.preventDefault();
    tab = tabs[i].dataset.tab;
    renderBoard();
    tabs[i].focus();
  });

  document.addEventListener("pointerdown", (e) => {
    if (current && !pop.contains(e.target) && !e.target.closest?.("[data-report]")) close(false);
  });
  window.addEventListener("resize", position);
  bar.addEventListener("scroll", position, { passive: true });
  document.getElementById("topbar")?.addEventListener("scroll", position, { passive: true });

  return {
    open(key) {
      const btn = buttons().find((b) => b.dataset.report === key);
      if (btn) opts.whenReady(() => open(key, btn));
    },
    close,
    toggle(key) {
      if (current?.key === key) close();
      else this.open(key);
    },
    build,
    get isOpen() { return !!current; },
    get key() { return current?.key ?? null; },
  };
}
