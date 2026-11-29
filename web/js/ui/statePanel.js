import { css } from "../color.js";
import { esc, popShort, money, int } from "../format.js";
import { isCapital } from "../world.js";
import { yieldGrid, amenities, industries, gdpRow, popLine, growthSpan, showPanel, countryOf } from "./infoPanel.js";
import { tr, EN } from "../i18n.js";

const TYPE_KO = {
  "Province": "성·도", "Metropolitan City": "광역시", "Capital Metropolitan City": "특별시", "Special self-governing city": "특별자치시",
  "Special City": "특별시", "Municipality": "직할시", "Autonomous Region": "자치구", "Special Administrative Region": "특별행정구",
  "Prefecture": "현", "Metropolis": "도", "Circuit": "도", "Urban Prefecture": "부", "Region": "주", "Republic": "공화국",
  "Territory": "지방", "Autonomous Province": "자치주", "Autonomous Okrug": "자치구", "Federal City": "연방시", "Capital City": "수도",
};
export const kindOf = (geo) => (EN ? geo?.type || "Region" : TYPE_KO[geo?.type] || "지역");

function energyHtml(st) {
  const e = st.energy;
  if (!e || !e.total) return "";
  const names = tr(
    { nuclear: "원자력", hydro: "수력", coal_plant: "석탄", gas_plant: "가스", oil_plant: "석유", geothermal: "지열", wind: "풍력", solar: "태양광" },
    { nuclear: "Nuclear", hydro: "Hydro", coal_plant: "Coal", gas_plant: "Gas", oil_plant: "Oil", geothermal: "Geothermal", wind: "Wind", solar: "Solar" },
  );
  const rows = Object.entries(e.by_type).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1])
    .map(([k, v]) => `<div class="stat-row"><span class="sl">${esc(names[k] || k)} <span class="muted">(${e.sites[k]}${tr("곳", e.sites[k] === 1 ? " site" : " sites")})</span></span><span><b>${int(v)} MW</b></span></div>`).join("");
  return rows + `<p class="muted small">${esc(e.note || "")}</p>`;
}

/**
 * Opens the panel for province `idx` (index into world.json states / states.json).
 * ctx: {w, nation, states (states.json or null), cities, onClose, onPedia, onCity(city)}
 */
export function openStatePanel(idx, ctx) {
  const { w, nation } = ctx;
  const geo = w.raw.states[idx] || {};
  let st = ctx.states?.[idx];
  if (st && geo.fips && st.fips && st.fips !== geo.fips) st = ctx.states.find((s) => s.fips === geo.fips);
  st = st || { ...geo };
  const name = st.name || geo.name || tr("지역", "Region");
  const abbr = st.abbr || geo.abbr || "";
  const count = ctx.states?.length || w.raw.states.length;
  const c = countryOf(nation, st.country || geo.country);

  const cities = (ctx.cities || []).filter((x) => (x.states || []).includes(abbr)).slice(0, 8);
  const cityRows = cities.length
    ? `<div class="city-list">${cities
        .map((x) => `<button class="city-row" data-city="${esc(x.id)}" title="${esc(x.full || x.name)}">
            <span class="cr-name">${isCapital(x) ? "★ " : ""}${esc(x.name)}</span>
            <span class="cr-pop">${popShort(x.population)}</span><span class="cr-go" aria-hidden="true">›</span></button>`)
        .join("")}</div>`
    : `<p class="muted">${tr("이 지역에는 지도에 오른 도시가 없습니다.", "No cities on the map in this province.")}</p>`;

  const hasEcon = st.population != null || st.yields;
  showPanel({
    kind: "state",
    kindLabel: `${kindOf(geo)}${c ? ` · ${c.short}` : ""}`,
    stripe: css(w.stateColor[idx] || [190, 190, 190]),
    title: name,
    sub: `${esc(st.name_en || geo.name_en || "")}${geo.fips ? ` · ${esc(geo.fips)}` : ""}`,
    headExtra: hasEcon ? popLine(st, growthSpan(st, c)) : "",
    sections: [
      st.yields && { title: tr("산출량 · 지도의 성·도 가운데 순위", "Yields · rank among the provinces on the map"), html: `<div class="yield-grid">${yieldGrid(nation, st.yields, st.ranks, count)}</div>` },
      hasEcon && { title: tr("경제", "Economy"), html: gdpRow(st) + amenities(st, nation) },
      st.sectors !== undefined && { title: tr("산업 구조 · GDP 비중", "Industry mix · share of GDP"), html: industries(st, nation) },
      { title: tr("큰 도시", "Big cities"), html: cityRows },
      st.energy?.total && { title: tr("지도의 발전소", "Power plants on the map"), html: energyHtml(st) },
    ],
    foot: tr(`출처: GHS-POP 2025(인구), Kummu 외 2025(GDP, PPP), DOSE·세계은행(산업 비중), 위키데이터(과학·문화). 순위는 지도의 ${count}개 성·도 가운데(1 = 가장 큼).`, `Sources: GHS-POP 2025 (population), Kummu et al. 2025 (GDP, PPP), DOSE and the World Bank (industry mix), Wikidata (science, culture). Ranks are among the ${count} provinces on the map (1 = largest).`),
    onClose: ctx.onClose,
    onPedia: ctx.onPedia,
    wire(panel) {
      panel.querySelectorAll("[data-city]").forEach((b) => {
        b.onclick = () => {
          const x = ctx.cities.find((y) => y.id === b.dataset.city);
          if (x) ctx.onCity(x);
        };
      });
    },
  });
}
