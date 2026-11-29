// City View "Districts": the metro's real industry specialisation (districts.json, BLS QCEW) as strategy-game
// districts, plus the Encampment tier from military.json (installations + armed-forces residents).
//
//   cityDistricts(ddata, mil, id) → [district]   the metro's districts, strongest first, each with what the dock and
//                                                the map plaques need ({id, name, short, color, icon, lq, emp, …})
//   badgeOf(ddata, id) → {label, text, color, icon, district} | null | undefined   the city-type badge
//   districtsHtml(m, ddata, mil) → HTML          the section body
//   badgeHtml(m, ddata) → HTML                   the header badge
import { esc, int, pct } from "../../format.js";
import { compact, money } from "./fmt.js";
import { icon } from "../../ui/icon.js";
import { hasIcon } from "../../icons.js";
import { tr } from "../../i18n.js";

// Icons the district catalog names (d-*) are not drawn yet; until they are, a near icon from the set stands in,
// and canvas plaques without any icon get the letter in `mark`.
const FALLBACK = {
  campus: ["y-science", "🎓"], commercial_hub: ["i-finance", "💰"], industrial_zone: ["i-manufacturing", "🏭"],
  harbor: ["i-transportation", "⚓"], theater_square: ["i-arts", "🎭"], entertainment_complex: ["i-accommodation", "🎡"],
  aerodrome: ["i-transportation", "✈️"], government_plaza: ["i-public_admin", "🏛"], encampment: [null, "⛺"],
  aqueduct: ["i-utilities", "💧"],
};
const SHORT = {
  campus: tr("학원", "Campus"), commercial_hub: tr("상업", "Commercial"), industrial_zone: tr("산업", "Industrial"), harbor: tr("항만", "Harbor"), theater_square: tr("극장가", "Theater"),
  entertainment_complex: tr("유산", "Wonders"), aerodrome: tr("비행장", "Aerodrome"), government_plaza: tr("청사", "Government"), encampment: tr("주둔지", "Encampment"),
  aqueduct: tr("댐·발전", "Dam & power"),
};
const TIER = { garrison: tr("주둔지", "Encampment"), fortress: tr("요새", "Fortress") };

const catCache = new WeakMap();
function catalog(ddata) {
  let m = catCache.get(ddata);
  if (!m) catCache.set(ddata, (m = new Map((ddata?.catalog || []).map((c) => [c.id, c]))));
  return m;
}

export function iconFor(id, cat) {
  if (cat?.icon && hasIcon(cat.icon)) return cat.icon;
  const f = FALLBACK[id]?.[0];
  return f && hasIcon(f) ? f : null;
}

const instCache = new WeakMap();
function installationsById(mil) {
  let m = instCache.get(mil);
  if (!m) instCache.set(mil, (m = new Map((mil?.installations || []).map((i) => [i.id, i]))));
  return m;
}

/**
 * The metro's districts: districts.json entries (strongest first), with military.json's Encampment merged in (its
 * tier label; added at the end when only military.json has one).
 */
export function cityDistricts(ddata, mil, id) {
  const cat = catalog(ddata);
  const row = ddata?.cities?.[id] || null;
  const mc = mil?.cities?.[id] || null;
  const out = [];
  for (const d of row?.districts || []) {
    const c = cat.get(d.id) || {};
    const spec = d.via === "specialty" && d.sub;
    out.push({
      ...d, name: c.name || d.id, color: c.color || "#5a6a7a", icon: iconFor(d.id, c), emoji: FALLBACK[d.id]?.[1] || "◆",
      cat: c, subName: d.sub ? c.sub?.[d.sub] || ddata.industries?.[d.sub]?.title || d.sub : null,
      // The map plaque: a speciality-qualified district is labelled by that speciality (its own LQ is the reason).
      short: spec ? c.sub?.[d.sub] || SHORT[d.id] : SHORT[d.id] || c.name || d.id,
      mapLq: spec ? d.sub_lq : d.lq,
      military: d.id === "encampment" ? mc : null,
    });
  }
  if (mc && !out.some((d) => d.id === "encampment")) {
    const c = cat.get("encampment") || {};
    out.push({
      id: "encampment", name: c.name || tr("주둔지", "Encampment"), color: c.color || "#8a4a3a", icon: iconFor("encampment", c), emoji: "⛺",
      cat: c, lq: null, emp: null, short: TIER[mc.tier] || tr("주둔지", "Encampment"), mapLq: null, military: mc, militaryOnly: true,
    });
  }
  for (const d of out) {
    if (d.military) d.tierLabel = TIER[d.military.tier] || d.military.tier;
  }
  return out;
}

/** The city-type badge; undefined while districts.json is loading, null when there is none. */
export function badgeOf(ddata, id) {
  if (!ddata) return ddata; // undefined (loading) or null (missing)
  const row = ddata.cities?.[id];
  if (!row) return null;
  if (!row.badge) return { label: tr("다양한 도시", "Diverse city"), text: tr("규칙을 통과한 지구가 없다: 두드러진 특화가 없다.", "No district passed the rules: no standout specialisation."), color: "#6a7484", icon: null, district: null };
  const c = catalog(ddata).get(row.badge.district) || {};
  return { ...row.badge, color: c.color || "#6a7484", icon: iconFor(row.badge.district, c), emoji: FALLBACK[row.badge.district]?.[1] };
}

export function badgeHtml(m, ddata) {
  const b = badgeOf(ddata, m.city.id);
  if (!b) return "";
  return `<span class="cv-type${b.district ? "" : " plain"}" style="--tc:${esc(b.color)}" title="${tr("도시 유형", "City type")}: ${esc(b.text || b.label)}">
    <span class="cv-type-ic">${icon(b.icon, b.emoji || "◆", { size: 13 })}</span>${esc(b.label)}</span>`;
}

const ge = (lb) => (lb ? "≥" : "");
const signed = (x) => (x == null ? "–" : `${x >= 0 ? "+" : "−"}${Math.abs(x * 100).toFixed(1)}%`);

function lqTag(lq, lb, tip) {
  if (lq == null) return "";
  const cls = lq >= 1.25 ? "hi" : lq <= 0.75 ? "lo" : "mid";
  return `<span class="cv-lq ${cls}" title="${esc(tip || tr(`그 나라 평균의 ${lq.toFixed(2)}배`, `${lq.toFixed(2)}× the country average`))}">×${lq.toFixed(1)}</span>`;
}

function districtCard(d, ddata, mil) {
  const c = d.cat || {};
  const facts = [];
  if (d.emp != null) facts.push(`<div><span>${d.id === "campus" ? tr("대학", "Universities") : d.id === "theater_square" ? tr("박물관", "Museums") : d.id === "harbor" ? tr("항구", "Ports") : d.id === "aerodrome" ? tr("공항", "Airports") : d.id === "encampment" ? tr("기지", "Bases") : d.id === "entertainment_complex" ? tr("세계유산", "World Heritage sites") : tr("수", "Count")}</span><b>${int(d.emp)}</b><small>${tr("곳", "")}</small></div>`);
  let milHtml = "";
  if (d.military) {
    const mc = d.military;
    const inst = installationsById(mil);
    const names = (mc.installations || []).map((i) => inst.get(i)?.name).filter(Boolean);
    milHtml = `<div class="cv-dc-mil"><p><b>${esc(d.tierLabel || "")}</b>${mc.naval ? tr(" (해군)", " (naval)") : ""}${tr(`: 도시 가까이 위키데이터의 군사 기지 ${int(mc.installation_count)}곳.`, `: ${int(mc.installation_count)} military ${mc.installation_count === 1 ? "base" : "bases"} from Wikidata near the city.`)}</p>
      ${names.length ? `<p class="cv-dc-inst">${names.slice(0, 5).map((n) => `<span>${esc(n)}</span>`).join("")}</p>` : ""}</div>`;
  }
  return `<div class="cv-dc" style="--dc:${esc(d.color)}" title="${esc(c.description || "")}">
    <div class="cv-dc-h"><span class="cv-dc-hex">${icon(d.icon, d.emoji, { size: 18 })}</span>
      <div class="cv-dc-t"><b>${esc(d.name)}</b><small>${esc(c.description || "")}</small></div>
      ${d.lq != null ? lqTag(d.lq, false, tr(`그 나라 평균의 ${d.lq.toFixed(2)}배`, `${d.lq.toFixed(2)}× the country average`)) : ""}</div>
    ${facts.length ? `<div class="cv-dc-f">${facts.join("")}</div>` : ""}
    ${d.note ? `<p class="cv-dc-sub">${esc(d.note)}</p>` : ""}${milHtml}
  </div>`;
}

/** The Districts section body. ddata: districts.json (undefined while loading, null when missing). */
export function districtsHtml(m, ddata, mil) {
  if (ddata === undefined) return `<p class="muted cv-note">${tr("지구를 불러오는 중…", "Loading districts…")}</p>`;
  if (!ddata) return `<p class="muted cv-note">${tr("지구 자료가 없습니다.", "No district data available.")}</p>`;
  const id = m.city.id;
  const list = cityDistricts(ddata, mil, id);
  const b = badgeOf(ddata, id);
  const lead = `<p class="cv-lead">${b?.district ? `<b class="cv-type-l" style="--tc:${esc(b.color)}">${esc(b.label)}</b> · ${esc(b.text || "")}` : esc(b?.text || "")}</p>`;
  const cards = list.length
    ? `<div class="cv-dcs">${list.map((d) => districtCard(d, ddata, mil)).join("")}</div>`
    : `<p class="muted cv-note">${tr("규칙을 통과한 지구가 없습니다.", "No district passed the rules.")}</p>`;
  return `${lead}
    ${cards}
    <div class="cv-schematic">
      <p>${tr("<b>◆ 지도에서</b> 지구마다 도시 가까운 육각형에 명판이 섭니다. 위치는 그림일 뿐, 실제 시설의 자리가 아닙니다.", "<b>◆ On the map</b>, each district gets a plaque on a hex near the city. The position is only illustrative, not where the real facilities are.")}</p>
    </div>
    <details class="cv-more cv-rule"><summary>${tr("지구를 정하는 규칙", "How districts are decided")}</summary>
      <p>${esc(ddata.rule?.text || "")}</p>
    </details>
    <p class="cv-note">${esc(ddata.vintage || "")}. ${tr("×N = 그 나라 평균과 비교한 배수.", "×N = multiple of the country average.")}</p>`;
}
