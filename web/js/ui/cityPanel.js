import { css } from "../color.js";
import { esc, int } from "../format.js";
import { isCapital } from "../world.js";
import { yieldGrid, amenities, industries, gdpRow, popLine, growthSpan, showPanel, hidePanel, countryOf } from "./infoPanel.js";
import { tr } from "../i18n.js";

// A tiny population sparkline from pop_series ({year: people}).
function sparkline(series) {
  const pts = Object.entries(series || {}).filter(([, v]) => Number.isFinite(v)).sort((a, b) => a[0] - b[0]);
  if (pts.length < 3) return "";
  const vs = pts.map(([, v]) => v);
  const lo = Math.min(...vs), hi = Math.max(...vs);
  const W = 300, H = 46, pad = 4;
  const xy = pts.map(([y, v], k) => [pad + (k / (pts.length - 1)) * (W - 2 * pad), H - pad - (hi > lo ? ((v - lo) / (hi - lo)) * (H - 2 * pad) : (H - 2 * pad) / 2)]);
  const d = xy.map(([x, y], k) => `${k ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`).join("");
  return `<svg class="spark" viewBox="0 0 ${W} ${H}" width="100%" height="${H}" role="img" aria-label="${tr("인구 추이", "Population trend")}">
    <path d="${d}" fill="none" stroke="#e3c27a" stroke-width="2"/></svg>
    <div class="spark-axis muted small"><span>${pts[0][0]}${tr("년", "")} ${int(vs[0])}</span><span>${pts.at(-1)[0]}${tr("년", "")} ${int(vs.at(-1))}</span></div>`;
}

/**
 * ctx: {w, nation, onClose, onPedia, onState(stateIndex)}
 */
export function openCityPanel(city, ctx) {
  const { w, nation } = ctx;
  const owner = city.cell != null ? w.raw.owner[city.cell] : -1;
  const col = css(w.stateColor[owner] || [190, 190, 190]);
  const c = countryOf(nation, city.country);

  const states = (city.states || [])
    .map((abbr) => ({ abbr, i: w.raw.states.findIndex((s) => s.abbr === abbr) }))
    .map(({ abbr, i }) => (i >= 0 && ctx.onState
      ? `<button class="chip" data-state="${i}" title="${esc(w.raw.states[i].name)}${tr(" 열기", "")}">${esc(w.raw.states[i].name)}</button>`
      : `<span class="chip">${esc(abbr)}</span>`))
    .join("") + (c ? `<span class="chip" title="${esc(c.name)}">${esc(c.emblem || "")} ${esc(c.short)}</span>` : "");

  const growth = growthSpan(city, c);
  const rel = city.plausibility && city.plausibility !== "High" ? `<p class="muted small">${tr(`UN이 이 도시 인구의 신뢰도를 '${city.plausibility === "Low" ? "낮음" : "보통"}'으로 표시했다.`, `The UN rates the reliability of this city's population figure as "${city.plausibility === "Low" ? "low" : "medium"}".`)}</p>` : "";
  showPanel({
    kind: "city",
    stripe: col,
    title: city.name,
    titleHtml: `${isCapital(city) ? `<span class="cap" title="${tr("수도", "Capital")}">★</span> ` : ""}${esc(city.name)}`,
    sub: `${esc(city.name_en || "")}${states ? `<div class="chips">${states}</div>` : ""}`,
    headExtra: popLine(city, growth),
    sections: [
      { title: tr("산출량", "Yields"), html: `<div class="yield-grid">${yieldGrid(nation, city.yields)}</div>` },
      { title: tr("경제", "Economy"), html: gdpRow(city) + amenities(city, nation) },
      { title: tr("산업 구조 · GDP 비중", "Industry mix · share of GDP"), html: industries(city, nation) },
      city.pop_series && { title: tr("인구 추이", "Population trend"), html: sparkline(city.pop_series) + rel },
    ],
    foot: tr(`출처: UN WUP 2025(인구·면적), Kummu 외 2025(GDP, PPP), 위키데이터(과학·문화). ≈ 도시 GDP는 인구 × 도시 면적 안의 1인당 GDP로 낸 추정치.`, `Sources: UN WUP 2025 (population, area), Kummu et al. 2025 (GDP, PPP), Wikidata (science, culture). ≈ City GDP is an estimate: population × GDP per person inside the city's area.`),
    onClose: ctx.onClose,
    onPedia: ctx.onPedia,
    wire(panel) {
      panel.querySelectorAll("[data-state]").forEach((b) => (b.onclick = () => ctx.onState(+b.dataset.state)));
    },
  });
}

export const closeCityPanel = hidePanel;
