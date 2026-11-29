// City View "Citizens" rows: the metro's people as rows of small figures (citizens.json, ACS 1-year).
//
//   citizensHtml(m, data) → HTML      the rows (placeholders for the figure canvases)
//   mountCitizens(host, m, data)       paints the figures and wires the hover / focus read-out
//
// Each row: N figures (workforce 20, ages 10, commute 10 from the file; education and origins 10, rounded here with
// the same largest-remainder method), a caption ("each figure ≈ 72K workers"), a read-out line that a hovered or
// focused figure fills ("1 in 7 workers in San Jose is an engineer, coder or scientist (US: 1 in 14)"), and a thin
// U.S. bar for comparison. A row Census left out is said so, never drawn as zeros.
import { REGION_TEXT } from "../../region.js";
import { tr, EN } from "../../i18n.js";
import { esc, int, pct } from "../../format.js";
import { compact } from "./fmt.js";
import { CATEGORY_COLOR, figureCanvas, loadPainter } from "./figures.js";

const ROWS = [
  { id: "workforce", title: tr("일하는 사람", "Workforce"), sub: tr("산업별 취업자 · 나라 전체", "workers by sector · whole country"), noun: tr(["취업자", "취업자"], ["worker", "workers"]), n: null },
  { id: "age", title: tr("세대", "Generations"), sub: tr("연령대별 인구 · 나라 전체", "people by age · whole country"), noun: tr(["주민", "주민"], ["resident", "residents"]), n: null },
];

// What each category does, for "취업자 10명 중 3명은 …".
const PHRASE = {
  workforce: {
    farmer: tr("농림어업에서 일합니다", ["works in farming, forestry or fishing", "work in farming, forestry or fishing"]),
    maker: tr("광업·제조업·건설업에서 일합니다", ["works in mining, manufacturing or construction", "work in mining, manufacturing or construction"]),
    service: tr("서비스업에서 일합니다", ["works in services", "work in services"]),
  },
  age: {
    child: tr("14세 이하 어린이입니다", ["is a child aged 14 or under", "are children aged 14 or under"]),
    midlife: tr("15–64세입니다", ["is aged 15–64", "are aged 15–64"]),
    elder: tr("65세 이상입니다", ["is aged 65 or over", "are aged 65 or over"]),
  },
};

// Short legend labels.
const SHORT = {
  workforce: { farmer: tr("농림어업", "Farming"), maker: tr("광공업·건설", "Industry"), service: tr("서비스", "Services") },
  age: { child: tr("0–14세", "Ages 0–14"), midlife: tr("15–64세", "15–64"), elder: tr("65세+", "65+") },
};

/** Largest-remainder rounding of counts into n figures (the pipeline's method, for rows without figures). */
export function largestRemainder(counts, keys, n) {
  const tot = keys.reduce((a, k) => a + (counts[k] || 0), 0);
  if (!(tot > 0)) return null;
  const raw = keys.map((k) => ((counts[k] || 0) / tot) * n);
  const out = raw.map(Math.floor);
  let left = n - out.reduce((a, v) => a + v, 0);
  const order = raw.map((v, j) => [v - Math.floor(v), j]).sort((a, b) => b[0] - a[0] || a[1] - b[1]);
  for (let k = 0; k < left; k++) out[order[k][1]]++;
  return Object.fromEntries(keys.map((k, j) => [k, out[j]]));
}

/** "10명 중 1명", "10명 중 3명". */
export function oneIn(share) {
  if (share == null || !Number.isFinite(share)) return null;
  if (share <= 0) return { text: tr("아무도", "none"), plural: true };
  if (share < 0.001) return { text: tr("1,000명 중 1명도 안 되는 사람", "fewer than 1 in 1,000"), plural: false };
  if (share >= 0.3) {
    const k = Math.round(share * 10);
    return k >= 10 ? { text: tr("거의 모두", "nearly all"), plural: true } : { text: tr(`10명 중 ${k}명`, `${k} in 10`), plural: k !== 1 };
  }
  return { text: tr(`${int(Math.round(1 / share))}명 중 1명`, `1 in ${int(Math.round(1 / share))}`), plural: false };
}

function sentence(rowId, key, share, natShare, placeName, noun) {
  const a = oneIn(share);
  if (!a) return "";
  const ph = PHRASE[rowId]?.[key] || tr("이 무리에 듭니다", ["is in this group", "are in this group"]);
  const reg = oneIn(natShare);
  if (EN) {
    const lead = a.text.charAt(0).toUpperCase() + a.text.slice(1);
    return `${lead} ${noun[1]} in ${placeName} ${a.plural ? ph[1] : ph[0]}${reg ? ` (${REGION_TEXT.short} overall: ${reg.text})` : ""}`;
  }
  return `${placeName}의 ${noun[1]} ${a.text}은(는) ${ph}${reg ? ` (${REGION_TEXT.short} 전체: ${reg.text})` : ""}`;
}

function rowModel(rowDef, row, nat, groups, figuresN) {
  const keys = (groups[rowDef.id] || []).map((g) => g.key);
  const n = figuresN[rowDef.id] ?? rowDef.n ?? 10;
  const figs = row.figures || largestRemainder(row.counts || {}, keys, n);
  const natFigs = nat?.figures || (nat ? largestRemainder(nat.counts || {}, keys, n) : null);
  return { keys, n, figs, natFigs };
}

// Specialists by row/key from the file (ratios from unrounded shares).
function specMap(city) {
  const m = new Map();
  for (const s of city?.specialists || []) m.set(`${s.row}|${s.key}`, s);
  return m;
}

/** The Citizens rows. data = citizens.json (or null / undefined while loading). */
export function citizensHtml(m, data) {
  const c = m.city;
  if (data === undefined) return `<p class="muted cv-note">${tr("시민 구성을 불러오는 중…", "Loading the citizen mix…")}</p>`;
  if (!data || !data.cities) return `<p class="muted cv-note">${tr("시민 구성 자료가 없습니다.", "No citizen data available.")}</p>`;
  const row0 = data.cities[c.id];
  const co = (m.nation.countries || []).find((x) => x.iso3 === c.country);
  const place = co?.short || tr("이 나라", "this country");
  if (!row0 || (!row0.workforce && !row0.age)) {
    return `<p class="muted cv-note">${tr(`세계은행은 ${esc(place)}의 인구 구성을 공표하지 않아 시민 그림이 없습니다.`, `The World Bank does not publish the make-up of ${esc(place)}'s population, so there are no citizen figures.`)}</p>`;
  }
  const nat = data.national || {};
  const groups = data.groups || {};
  const label = Object.fromEntries(Object.entries(groups).map(([r, gs]) => [r, Object.fromEntries(gs.map((g) => [g.key, g.label]))]));
  const chip = (v, fmt, lbl, tip) => (v == null ? "" : `<div class="cv-cz-chip" title="${esc(tip)}"><b>${fmt(v)}</b><span>${esc(lbl)}</span></div>`);

  const rows = ROWS.map((rd) => {
    const row = row0[rd.id];
    const head = `<div class="cv-cz-h"><b>${esc(rd.title)}</b><span>${esc(rd.sub)}</span></div>`;
    if (!row) return "";
    const { keys, n, figs } = rowModel(rd, row, nat[rd.id], groups, data.figures || {});
    if (!figs) return "";
    const per = row.total / n;
    const cells = [];
    for (const k of keys) {
      for (let j = 0; j < (figs[k] || 0); j++) {
        cells.push(`<span class="cv-fig" tabindex="${j ? -1 : 0}" role="img" data-k="${esc(k)}" aria-label="${esc(label[rd.id]?.[k] || k)}"></span>`);
      }
    }
    const legend = keys.map((k) => {
      const sh = row.shares?.[k], us = nat[rd.id]?.shares?.[k];
      return `<span class="cv-cz-k${figs[k] ? "" : " zero"}" data-k="${esc(k)}" title="${esc(label[rd.id]?.[k] || k)}: ${sh != null ? pct(sh, 1) : "–"}${us != null ? ` (${REGION_TEXT.short} ${pct(us, 1)})` : ""}"><i style="background:${esc(CATEGORY_COLOR[rd.id]?.[k] || "#888")}"></i>${esc(SHORT[rd.id]?.[k] || k)} <small>${sh != null ? pct(sh, 0) : "–"}</small></span>`;
    }).join("");
    const regBar = nat[rd.id]?.shares ? `<div class="cv-cz-us" title="${tr(`${esc(REGION_TEXT.name)} ${esc(REGION_TEXT.group)} 전체, 같은 순서`, `All of ${esc(REGION_TEXT.name)}, same order`)}"><span>${tr("전체", "All")}</span><div>${keys.map((k) => {
      const v = nat[rd.id].shares[k] || 0;
      return v > 0 ? `<i style="flex:${v};background:${esc(CATEGORY_COLOR[rd.id]?.[k] || "#888")}" title="${esc(SHORT[rd.id]?.[k] || k)}: ${tr(`${REGION_TEXT.short} 전체 ${pct(v, 1)}`, `${REGION_TEXT.short} overall ${pct(v, 1)}`)}"></i>` : "";
    }).join("")}</div></div>` : "";
    const cap = tr(`그림 하나 ≈ ${compact(per)}명 · 모두 ${compact(row.total)}명 (${esc(place)} 전체${row.year ? `, ${row.year}` : ""})`, `Each figure ≈ ${compact(per)} people · ${compact(row.total)} in all (${esc(place)} overall${row.year ? `, ${row.year}` : ""})`);
    return `<div class="cv-cz-row" data-row="${rd.id}" style="--n:${n}">${head}
      <div class="cv-figs" role="group" aria-label="${esc(rd.title)}">${cells.join("")}</div>
      ${regBar}
      <div class="cv-cz-out" aria-live="polite" data-default="${esc(cap)}">${esc(cap)}</div>
      <div class="cv-cz-legend">${legend}</div>
    </div>`;
  }).join("");

  const age = row0.age || {};
  return `
    <div class="cv-cz-top">
      ${chip(age.life_expectancy, (v) => v.toFixed(1) + tr("세", " yrs"), tr("기대 수명", "Life expectancy"), tr(`${place}의 기대 수명 (세계은행)`, `Life expectancy in ${place} (World Bank)`))}
      ${chip(age.fertility, (v) => v.toFixed(2), tr("합계 출산율", "Fertility rate"), tr(`${place}의 합계 출산율 (세계은행)`, `Total fertility rate in ${place} (World Bank)`))}
      ${chip(row0.urban_share, (v) => v.toFixed(0) + "%", tr("도시 거주", "Urban"), tr(`${place} 인구 가운데 도시 거주 비율 (세계은행)`, `Share of ${place}'s population living in cities (World Bank)`))}
    </div>
    <p class="cv-warn">${tr(`도시별 연령·직업 자료는 ${esc(REGION_TEXT.group)}를 아우르는 하나의 출처가 없어, ${esc(place)} 전체의 구성을 그렸습니다. 아래 막대는 ${esc(REGION_TEXT.name)} ${esc(REGION_TEXT.group)} 전체입니다.`, `No single source has age and job data by city across ${esc(REGION_TEXT.group)}, so these figures show the make-up of all of ${esc(place)}. The thin bars below show all of ${esc(REGION_TEXT.name)}.`)}</p>
    <div class="cv-cz">${rows}</div>
    <p class="cv-note">${esc(data.vintage || tr("세계은행", "World Bank"))}. ${tr("그림은 반올림(최대 나머지 방식)해서 각 줄의 합이 맞습니다. 그림 위에 올리거나 누르면 비율이 나옵니다.", "Figures are rounded (largest-remainder method) so each row adds up. Hover over or tap a figure to see its share.")}</p>`;
}

/** Paint the figure canvases and wire the read-outs. */
export function mountCitizens(host, m, data) {
  if (!host || !data?.cities?.[m.city.id]) return;
  const row0 = data.cities[m.city.id];
  const nat = data.national || {};
  const dpr = Math.min(3, Math.max(1, Math.round((devicePixelRatio || 1) * 2) / 2));
  const paintAll = () => {
    host.querySelectorAll(".cv-cz-row[data-row]").forEach((rowEl) => {
      const rid = rowEl.dataset.row;
      rowEl.querySelectorAll(".cv-fig").forEach((el) => {
        const src = figureCanvas(rid, el.dataset.k, 36, dpr);
        const cv = document.createElement("canvas");
        cv.width = src.width;
        cv.height = src.height;
        cv.getContext("2d").drawImage(src, 0, 0);
        el.replaceChildren(cv);
      });
    });
    const g = host.querySelector("[data-great]");
    if (g) {
      const [rid, k] = g.dataset.great.split("|");
      const src = figureCanvas(rid, k, 36, dpr);
      const cv = document.createElement("canvas");
      cv.width = src.width;
      cv.height = src.height;
      cv.getContext("2d").drawImage(src, 0, 0);
      g.replaceChildren(cv);
    }
  };
  paintAll();
  // Once the citizen painter (render/art/people.js) loads, repaint the figures.
  loadPainter().then(() => { if (host.isConnected) paintAll(); });

  host.querySelectorAll(".cv-cz-row[data-row]").forEach((rowEl) => {
    const rid = rowEl.dataset.row;
    const rd = ROWS.find((r) => r.id === rid);
    const row = row0[rid];
    const out = rowEl.querySelector(".cv-cz-out");
    if (!row || !out) return;
    const show = (k) => {
      rowEl.querySelectorAll("[data-k]").forEach((el) => el.classList.toggle("lit", el.dataset.k === k));
      rowEl.classList.toggle("focus", !!k);
      if (!k) {
        out.textContent = out.dataset.default;
        out.classList.remove("on");
        return;
      }
      const sh = row.shares?.[k], us = nat[rid]?.shares?.[k];
      const co = (m.nation.countries || []).find((x) => x.iso3 === m.city.country);
      out.innerHTML = `${esc(sentence(rid, k, sh, us, co?.short || tr("이 나라", "this country"), rd.noun))}<small>${sh != null ? pct(sh, 1) : "–"}${us != null ? tr(` · ${REGION_TEXT.short} 전체 ${pct(us, 1)}`, ` · ${REGION_TEXT.short} overall ${pct(us, 1)}`) : ""}${row.counts?.[k] != null ? tr(` · ≈${compact(row.counts[k])}명`, ` · ≈${compact(row.counts[k])} people`) : ""}</small>`;
      out.classList.add("on");
    };
    let pinned = null;
    rowEl.addEventListener("pointerover", (e) => {
      const el = e.target.closest("[data-k]");
      if (el && rowEl.contains(el)) show(el.dataset.k);
    });
    rowEl.addEventListener("pointerleave", () => show(pinned));
    rowEl.addEventListener("focusin", (e) => {
      const el = e.target.closest("[data-k]");
      if (el) show(el.dataset.k);
    });
    rowEl.addEventListener("focusout", () => show(pinned));
    // A tap pins the category (phones have no hover); another tap on it lets go.
    rowEl.addEventListener("click", (e) => {
      const el = e.target.closest("[data-k]");
      if (!el) return;
      pinned = pinned === el.dataset.k ? null : el.dataset.k;
      show(pinned);
    });
  });
}
