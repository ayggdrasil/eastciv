// Shared building blocks for the city and state panels (both render into #city-panel).
import { compact, dollars, esc, int, money, pct, yieldValue } from "../format.js";
import { icon, glyph } from "./icon.js";

// Industry → a "district" glyph: SVG icons i-<key> from icons.js; these emoji are only the fallback.
export const DISTRICT_ICON = {
  agriculture: "🌾", mining: "⛏️", construction: "🏗️", manufacturing: "🏭", wholesale: "📦", retail: "🛍️",
  transportation: "🚢", utilities: "⚡", information: "📡", finance: "🏦", real_estate: "🏘️", professional: "🔬",
  management: "🏢", admin: "🗂️", education: "🎓", health: "🏥", arts: "🎭", accommodation: "🍽️", other: "🔧",
  public_admin: "🏛️",
};

const panelEl = () => document.getElementById("city-panel");

// Yield tiles; `ranks` (optional) adds "#3 / 213" under each.
export function yieldGrid(nation, yields, ranks = null, rankOf = 0) {
  return nation.yields
    .map((y) => {
      const v = yields?.[y.key];
      const r = ranks?.[y.key];
      const label = y.key === "gold" ? "GDP" : y.label;
      return `<div class="yield-tile" title="${esc(y.label)}${y.key === "gold" ? " (GDP, PPP)" : ""}: ${esc(y.description || "")}">
        <div class="ico" style="color:${esc(y.color)}">${glyph(y, 20)}</div>
        <div class="val" style="color:${esc(y.color)}">${yieldValue(y, v)}</div>
        <div class="lbl">${esc(label)}</div>
        ${r ? `<div class="rank" title="지도의 ${rankOf}곳 가운데 순위 (1 = 가장 큼)">${r}위 / ${rankOf}</div>` : ""}</div>`;
    })
    .join("");
}

// The country record (nation.json countries) of a city or province.
export const countryOf = (nation, iso) => (nation.countries || []).find((c) => c.iso3 === iso) || null;

// One "value ▲ reference" row; `refLabel` names what it is compared with (the country). higherIsGood: true / false / null.
export function statRow(ic, fallback, label, v, nv, fmt, higherIsGood, refLabel = "") {
  let cmp = "";
  if (v != null && nv != null && nv !== 0) {
    const ratio = v / nv;
    const cls = Math.abs(ratio - 1) < 0.03 || higherIsGood == null ? "" : (higherIsGood ? ratio >= 1 : ratio <= 1) ? "good" : "bad";
    const arrow = Math.abs(ratio - 1) < 0.03 ? "≈" : ratio > 1 ? "▲" : "▼";
    cmp = `<span class="cmp ${cls}">${arrow} ${esc(refLabel)} ${fmt(nv)}</span>`;
  }
  return `<div class="stat-row"><span class="sl">${icon(ic, fallback, { size: 14 })}${esc(label)}</span><span><b>${fmt(v)}</b>${cmp}</span></div>`;
}

const km2 = (x) => (x == null ? "–" : `${int(x)} km²`);
const dens = (x) => (x == null ? "–" : `${x >= 100 ? int(x) : x.toFixed(1)}명/km²`);

// Economy rows: GDP per person (vs the country), density, area; nominal GDP for countries.
export function amenities(o, nation) {
  const c = o.country ? countryOf(nation, o.country) : null;
  const ref = c ? `${c.short} 평균` : "지역 평균";
  const n = c || nation.nation || {};
  const pc = o.gdp_per_capita ?? (o.gdp && o.population ? o.gdp / o.population : null);
  const npc = n.gdp_per_capita ?? (n.gdp && n.population ? n.gdp / n.population : null);
  const nd = n.population && n.area_km2 ? n.population / n.area_km2 : null;
  return `
    ${statRow("l-income", "💵", "1인당 GDP (PPP)", pc, npc, money, true, ref)}
    ${statRow("l-people", "👥", "인구 밀도", o.density ?? (o.population && o.area_km2 ? o.population / o.area_km2 : null), nd, dens, null, ref)}
    ${o.area_km2 != null ? statRow(null, "🗺️", o.built_km2 != null ? "도시 면적" : "면적", o.area_km2, null, km2, null) : ""}
    ${o.built_km2 != null ? statRow(null, "🏗️", "건물이 덮은 땅", o.built_km2, null, km2, null) : ""}
    ${o.gdp_nominal_usd != null ? statRow("y-gold", "💰", `명목 GDP (${o.gdp_nominal_year || ""})`, o.gdp_nominal_usd, null, money, null) : ""}`;
}

// GDP by sector (agriculture, industry, services) with shares, compared with the country's shares.
export function industries(o, nation) {
  const sec = o.sectors;
  if (!sec) return `<p class="muted">산업별 자료가 없습니다${o.country === "PRK" ? " (북한은 산업별 GDP를 공표하지 않는다)" : ""}.</p>`;
  const tot = Object.values(sec).reduce((a, b) => a + (b || 0), 0) || 1;
  const c = o.country ? countryOf(nation, o.country) : null;
  const ctot = c?.sectors ? Object.values(c.sectors).reduce((a, b) => a + (b || 0), 0) : 0;
  const icons = { agriculture: ["i-agriculture", "🌾"], industry: ["i-manufacturing", "🏭"], services: ["i-finance", "🏦"] };
  const max = Math.max(...Object.values(sec)) / tot;
  return Object.entries(sec)
    .map(([k, v]) => {
      const share = v / tot;
      const cs = ctot ? (c.sectors[k] || 0) / ctot : null;
      const lq = cs ? share / cs : 1;
      const tip = `GDP 중 비중이 ${c?.short || "나라"} 전체의 ${lq.toFixed(1)}배`;
      const badge = cs && lq >= 1.3 ? `<span class="lq hi" title="${tip}">×${lq.toFixed(1)}</span>` : cs && lq <= 0.6 ? `<span class="lq lo" title="${tip}">×${lq.toFixed(1)}</span>` : "";
      return `<div class="ind"><span aria-hidden="true">${icon(icons[k]?.[0], icons[k]?.[1] || "•")}</span>
        <span>${esc(nation.industries?.[k] || k)}${badge}</span><span class="n">${money(v)} · ${pct(share, 0)}</span>
        <div class="bar"><i style="width:${(share / max) * 100}%;background:${lq >= 1.3 ? "#9fd76a" : "#c9a45c"}"></i></div></div>`;
    })
    .join("") + (o.sector_source ? `<p class="muted small">산업 비중: ${esc(o.sector_source)}</p>` : "");
}

export const gdpRow = (o) =>
  o.gdp != null
    ? `<div class="stat-row"><span class="sl">${icon("y-gold", "💰", { size: 14 })}${o.gdp_estimated ? "≈ " : ""}GDP (PPP${o.gdp_year ? `, ${o.gdp_year}` : ""})</span><span><b>${money(o.gdp)}</b>${
        o.population ? `<span class="cmp">1인당 ${money(o.gdp / o.population)}</span>` : ""}</span></div>`
    : "";

// " · ▲ 3.4% 2020년 이후" from growth / growth_years. Empty when growth is missing.
export function growthSpan(o, n = null) {
  if (!Number.isFinite(o?.growth)) return "";
  const yrs = Array.isArray(o.growth_years) && o.growth_years.length === 2 ? o.growth_years : null;
  const p = (g) => `${g >= 0 ? "+" : "−"}${Math.abs(g * 100).toFixed(1)}%`;
  const period = yrs ? `${yrs[0]}–${yrs[1]}` : "최근";
  const ref = Number.isFinite(n?.growth) ? ` (비교: ${p(n.growth)})` : "";
  const src = o.pop_series ? "UN WUP 2025" : "GHSL";
  const tip = `인구 변화 ${period}, ${src}: ${p(o.growth)}${ref}`;
  const cls = o.growth >= 0 ? "good" : "bad";
  return ` · <span class="growth ${cls}" title="${esc(tip)}">${o.growth >= 0 ? "▲" : "▼"} ${Math.abs(o.growth * 100).toFixed(1)}%${
    yrs ? ` <span class="since">${yrs[0]}년 이후</span>` : ""}</span>`;
}

export const popLine = (o, extra = "") =>
  `<div class="cp-pop">${icon("pop", "👥", { size: 16 })} <b>${int(o.population)}</b>명${extra}</div>`;

/**
 * Fill and show the panel.
 * spec: {kind: "city"|"state", stripe, title, sub, headExtra, sections: [{title, html}], foot, onClose, onPedia, wire(panel)}
 */
export function showPanel(spec) {
  const panel = panelEl();
  panel.dataset.kind = spec.kind;
  panel.setAttribute("aria-label", `${spec.kind === "state" ? "지역" : "도시"}: ${spec.title}`);
  panel.innerHTML = `
    <div class="sheet-grip" aria-hidden="true"></div>
    <div class="cp-head">
      <div class="stripe" style="background:${spec.stripe}"></div>
      <button class="icon-btn cp-close" aria-label="패널 닫기 (Esc)" title="닫기 (Esc)">${icon("close", "✕", { size: 13 })}</button>
      <div class="cp-kind">${spec.kindLabel || (spec.kind === "state" ? "지역" : "도시")}</div>
      <h2 class="cp-name">${spec.titleHtml ?? esc(spec.title)}</h2>
      ${spec.sub ? `<div class="cp-full">${spec.sub}</div>` : ""}
      ${spec.headExtra || ""}
    </div>
    ${spec.sections.filter(Boolean).map((s) => `<section class="cp-section"><h3>${s.title}</h3>${s.html}</section>`).join("")}
    <div class="cp-foot">${spec.foot || ""} <a href="#" data-pedia>연감 ›</a></div>`;
  panel.hidden = false;
  panel.scrollTop = 0;
  panel.classList.remove("dragging-sheet");
  panel.style.transform = "";
  document.body.classList.add("panel-open");
  panel.querySelector(".cp-close").onclick = spec.onClose;
  panel.querySelector("[data-pedia]").onclick = (e) => {
    e.preventDefault();
    spec.onPedia?.();
  };
  spec.wire?.(panel);
}

export function hidePanel() {
  const panel = panelEl();
  panel.hidden = true;
  panel.innerHTML = "";
  delete panel.dataset.kind;
  document.body.classList.remove("panel-open");
}

// Bottom-sheet swipe-down to close (mobile). Installed once.
export function installSheetSwipe(onClose) {
  const panel = panelEl();
  let start = null;
  panel.addEventListener("pointerdown", (e) => {
    if (e.pointerType === "mouse" || !matchMedia("(max-width: 700px)").matches) return;
    // Only from the grip/head, or anywhere while the sheet is scrolled to the top.
    const fromHead = e.target.closest(".sheet-grip, .cp-head");
    if (!fromHead && panel.scrollTop > 0) return;
    if (e.target.closest("button, a, input")) return;
    start = { y: e.clientY, id: e.pointerId, dy: 0, head: !!fromHead };
  });
  panel.addEventListener("pointermove", (e) => {
    if (!start || e.pointerId !== start.id) return;
    start.dy = Math.max(0, e.clientY - start.y);
    if (start.dy > 6 && (start.head || panel.scrollTop <= 0)) {
      panel.classList.add("dragging-sheet");
      panel.style.transform = `translateY(${start.dy}px)`;
    }
  });
  const end = (e) => {
    if (!start || e.pointerId !== start.id) return;
    const dy = start.dy;
    start = null;
    panel.classList.remove("dragging-sheet");
    panel.style.transform = "";
    if (dy > 80) onClose();
  };
  panel.addEventListener("pointerup", end);
  panel.addEventListener("pointercancel", end);
}
