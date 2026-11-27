// Hazards advisor: earthquakes of magnitude 5 and above since 1976 (USGS), by country and province, and the strongest.
import { REGION_TEXT } from "../../../region.js";
import { esc, fin } from "../core/util.js";
import { int, count3 } from "../core/fmt.js";
import { barList, stackedBars, sizeLegend } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { section, tiles, segmented, lensButton, sourcesHtml, topBy } from "../core/view.js";
import { focusPoint } from "../core/frame.js";
import { rowsHighlight, extendData, COUNTRY_SHORT } from "../core/data.js";
import { countryBars } from "./_common.js";

const MAG_COLOR = (m) => (m >= 8 ? "#ff5a3a" : m >= 7 ? "#ff9a3a" : m >= 6 ? "#ffd06a" : "#e8e0c0");

export async function mount(ctx) {
  const { app, data, el, link } = ctx;
  const { states } = data.levels;
  const files = await extendData(data, ["disasters"]);
  const dz = files.disasters?.quakes;
  if (!dz) {
    el.innerHTML = `<p class="adv-empty pad">disasters.json이 없어 보여 줄 것이 없습니다.</p>`;
    return {};
  }
  const byC = dz.by_country || {};
  const total = Object.values(byC).reduce((a, c) => a + c.count, 0);
  const m7 = Object.values(byC).reduce((a, c) => a + c.m7, 0);
  const top = dz.top || [];
  el.insertAdjacentHTML("beforeend", tiles([
    { label: `M${dz.min_mag}+ 지진`, value: int(total), sub: `${dz.years[0]}–${dz.as_of.slice(0, 4)}` },
    { label: "M7+", value: int(m7), sub: "큰 지진" },
    { label: "가장 강한 지진", value: top[0] ? `M${top[0].mag.toFixed(1)}` : "–", sub: top[0] ? `${top[0].date.slice(0, 4)} · ${COUNTRY_SHORT[top[0].country] || "바다"}` : "" },
  ]));

  const cBody = section(el, { title: "나라별", note: "진앙이 그 나라 육지에 있거나, 바다라면 약 150 km 안의 가장 가까운 육지가 그 나라인 지진." });
  let cm = "count";
  const cHost = document.createElement("div");
  segmented(cBody, { label: "규모", value: cm, options: [{ value: "count", label: "M5+" }, { value: "m6", label: "M6+" }, { value: "m7", label: "M7+" }], onChange: (v) => { cm = v; drawC(); } });
  cBody.appendChild(cHost);
  function drawC() {
    cHost.innerHTML = "";
    countryBars(cHost, ctx, {
      rank: true, ariaLabel: "나라별 지진", value: (c) => byC[c.iso3]?.[cm] ?? 0, text: (c, v) => int(v),
      sub: (c) => (byC[c.iso3]?.max ? `최대 M${byC[c.iso3].max.mag.toFixed(1)} (${byC[c.iso3].max.date.slice(0, 4)})` : ""),
    });
  }
  drawC();

  // --- strongest quakes ---------------------------------------------------------------------------------------------
  const tBody = section(el, { title: "가장 강한 지진", note: "지도의 원은 규모(에너지가 아니라 규모 자체의 크기)로 그린다. 누르면 진앙으로 날아간다." });
  const rows = top.map((q, i) => ({ key: q.id || String(i), name: q.place || "", q }));
  const table = createTable(tBody, {
    caption: "가장 강한 지진", rank: true, maxHeight: 320, rows,
    columns: [
      { key: "mag", label: "규모", width: "50px", value: (r) => r.q.mag, text: (r) => r.q.mag.toFixed(1) },
      { key: "date", label: "날짜", align: "l", width: "86px", value: (r) => r.q.date, text: (r) => r.q.date },
      { key: "where", label: "곳", align: "l", width: "minmax(0,2fr)", value: (r) => r.q.place, text: (r) => `${r.q.state ? `${r.q.state} · ` : ""}${r.q.place || ""}` },
      { key: "depth", label: "깊이", width: "58px", value: (r) => r.q.depth, text: (r) => (fin(r.q.depth) ? `${int(r.q.depth)} km` : "–"), hideBelow: 380 },
    ],
    sort: { key: "mag", dir: "desc" },
    onHover: (r) => { bubbles.setHot(r ? r.key : null); link.hover(r && r.q.cell >= 0 ? { cells: new Set([r.q.cell]), label: `M${r.q.mag.toFixed(1)}` } : null); },
    onClick: (r) => focusPoint(app, r.q.x, r.q.y, Math.max(app.cam.scale, (app.cam.fitScale || 1) * 3)),
  });
  const bubbles = ctx.bubbles("quakes", {
    rMax: 20, alpha: 0.5,
    tip: (b) => `<b>M${b.q.mag.toFixed(1)}</b> · ${esc(b.q.date)}<br>${esc(b.q.place || "")}${fin(b.q.depth) ? ` · 깊이 ${int(b.q.depth)} km` : ""}`,
    onHover: (b) => table.setHot(b ? b.key : null),
    onClick: (b) => { table.setHot(b.key); focusPoint(app, b.x, b.y, Math.max(app.cam.scale, (app.cam.fitScale || 1) * 3)); },
  });
  const val = (m) => 10 ** (m - 7); // radius ∝ √value: doubles the radius about every 0.6 magnitude
  bubbles.set(rows.map((r) => ({ key: r.key, x: r.q.x, y: r.q.y, value: val(r.q.mag), color: MAG_COLOR(r.q.mag), q: r.q })), { vMax: val(9.1) });
  tBody.insertAdjacentHTML("beforeend", sizeLegend([7, 8, 9].map(val), (v) => 20 * Math.sqrt(v / val(9.1)), (v) => `M${(Math.log10(v) + 7).toFixed(0)}`, "원 = 규모"));

  // --- by year --------------------------------------------------------------------------------------------------
  const yBody = section(el, { title: "해마다", note: `${REGION_TEXT.group} 땅(과 연안)의 M5+ 지진 수.${COUNTRY_SHORT.JPN ? " 2011년 동일본 대지진(M9.1)의 여진이 그해를 압도한다." : COUNTRY_SHORT.IDN ? " 2004년 수마트라-안다만 지진(M9.1)의 여진이 그 뒤 몇 해를 압도한다." : ""}` });
  const yrs = (dz.by_year || []).map((y) => ({ key: String(y.year), label: String(y.year), parts: Object.fromEntries((data.countries || []).map((c) => [c.iso3, y[c.iso3] || 0])) }));
  const keys = (data.countries || []).map((c) => ({ key: c.iso3, label: c.short, color: c.color }));
  stackedBars(yBody, { rows: yrs.slice(-25).reverse(), keys, fmt: (v) => int(v), ariaLabel: "연도별 지진", compact: true });

  // --- provinces ------------------------------------------------------------------------------------------------
  const sBody = section(el, { title: "성·도", note: "성·도마다 M5+ 지진 수와 가장 강했던 지진." });
  const lensRow = document.createElement("div");
  lensRow.className = "adv-row";
  for (const [id, label] of [["quakes", "지진 렌즈"], ["maxquake", "최대 규모 렌즈"]]) {
    const b = lensButton(app, id, label);
    if (b) lensRow.appendChild(b);
  }
  sBody.appendChild(lensRow);
  const sTable = createTable(sBody, {
    caption: "성·도 지진", rank: true, maxHeight: 300, rows: states.rows.filter((r) => r.v.quakes > 0),
    columns: [
      { key: "name", label: "성·도", align: "l", width: "minmax(0,1.3fr)", value: (r) => r.name, text: (r) => r.name },
      { key: "country", label: "나라", align: "l", width: "52px", value: (r) => r.v.country, text: (r) => r.v.country },
      { key: "quakes", label: "M5+", value: (r) => r.v.quakes, text: (r) => int(r.v.quakes) },
      { key: "m6", label: "M6+", value: (r) => r.v.quakes_m6, text: (r) => int(r.v.quakes_m6) },
      { key: "max", label: "최대", value: (r) => r.v.quake_max, text: (r) => (fin(r.v.quake_max) ? r.v.quake_max.toFixed(1) : "–") },
    ],
    sort: { key: "quakes", dir: "desc" },
    onHover: (r) => link.hover(r ? rowsHighlight(states, [r]) : null),
    onClick: (r) => states.focus(r),
  });

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["usgs_quakes"], [
    "진앙의 위치와 규모만 센다. 피해나 흔들림의 세기, 쓰나미는 들어 있지 않다.",
    "규모 5 이상은 전 세계 지진망이 1970년대부터 거의 빠짐없이 잡는다. 더 작은 지진은 나라마다 기록이 다르다.",
    "여진도 하나씩 센다: 큰 지진이 난 해에는 수가 크게 뛴다.",
  ]));
  return {
    onMapHover(h) {
      const r = h.cell >= 0 ? states.rowAtCell(h.cell) : null;
      sTable.setHot(r ? r.key : null);
    },
  };
}
