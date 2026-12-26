// Land advisor: land cover of the six countries, where each cover dominates, the provinces' make-up and farming.
import { REGION_TEXT } from "../../../region.js";
import { tr } from "../../../i18n.js";
import { esc, fin, ratio } from "../core/util.js";
import { pct, int, count3 } from "../core/fmt.js";
import { shareBar, barList, donut, smallMultiples } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { section, tiles, segmented, lensButton, sourcesHtml, topBy, frameBtn } from "../core/view.js";
import { LAND_KEYS, LAND_LABEL, LAND_COLOR, rowsHighlight } from "../core/data.js";

const LENS_OF = { forest: "forest", crop: "farmland", pasture: "farmland", developed: "developed" };

export function mount(ctx) {
  const { app, data, el, link } = ctx;
  const w = app.w;
  const P = w.raw.pct;
  const owner = w.raw.owner;
  const { states } = data.levels;
  if (!P) {
    el.innerHTML = `<p class="adv-empty pad">${tr("world.json에 토지피복 비율이 없습니다.", "world.json has no land-cover shares.")}</p>`;
    return {};
  }

  // --- national shares and dominant cover per hex ---------------------------------------------------------------
  const sums = Object.fromEntries(LAND_KEYS.map((k) => [k, 0]));
  const dominant = new Map(LAND_KEYS.map((k) => [k, []]));
  let cells = 0;
  for (let i = 0; i < w.grid.size; i++) {
    if (!(owner[i] >= 0)) continue;
    let tot = 0, best = null, bv = 0;
    for (const k of LAND_KEYS) {
      const v = P[k]?.[i] || 0;
      tot += v;
      if (v > bv) { bv = v; best = k; }
    }
    if (tot <= 0) continue; // no land-cover samples
    cells++;
    for (const k of LAND_KEYS) sums[k] += P[k]?.[i] || 0;
    dominant.get(best).push(i);
  }
  const share = Object.fromEntries(LAND_KEYS.map((k) => [k, cells ? sums[k] / (cells * 100) : 0]));
  const other = Math.max(0, 1 - LAND_KEYS.reduce((a, k) => a + share[k], 0));

  el.insertAdjacentHTML("beforeend", tiles([
    { label: tr("산림", "Forest"), value: pct(share.forest, 0), sub: tr("땅 중", "of the land"), color: LAND_COLOR.forest },
    { label: tr("농경지", "Farmland"), value: pct(share.crop + share.pasture, 0), sub: tr("농경 + 혼합지", "cropland + mosaic"), color: LAND_COLOR.crop },
    { label: tr("시가지", "Built-up"), value: pct(share.developed, 1), sub: tr("인공 지표", "artificial surfaces"), color: LAND_COLOR.developed },
  ]));

  // --- composition ----------------------------------------------------------------------------------------------
  const cBody = section(el, { title: tr("무엇이 땅을 덮고 있나", "What covers the land"), kicker: REGION_TEXT.group, note: tr("토지피복 유형별 땅의 비율(ESA CCI 2020, 모든 육각형 평균). 유형에 올리면 그것이 가장 큰 육각형이 밝아지고, 누르면 고정된다.", "Share of the land by land-cover type (ESA CCI 2020, averaged over all hexes). Hover a type to light the hexes where it is the largest; click to pin it.") });
  let pinned = null;
  const parts = [...LAND_KEYS.map((k) => ({ key: k, label: LAND_LABEL[k], value: share[k], color: LAND_COLOR[k], text: pct(share[k]) })), { key: "other", label: tr("기타 (나지, 모래, 빙설, 툰드라)", "Other (bare ground, sand, snow and ice, tundra)"), value: other, color: "#6c6358", text: pct(other) }].sort((a, b) => (a.key === "other") - (b.key === "other") || b.value - a.value);
  const domHighlight = (k, dim = true) => (dominant.has(k) ? { cells: new Set(dominant.get(k)), dimOthers: dim, color: LAND_COLOR[k] } : null);
  const sb = shareBar(cBody, {
    parts,
    onHover: (p) => link.hover(p && p.key !== "other" ? { ...domHighlight(p.key), color: "#fff3c4" } : null),
    onClick: (p) => pin(p.key === "other" || pinned === p.key ? null : p.key),
  });
  const pinInfo = document.createElement("div");
  pinInfo.className = "adv-brushinfo";
  cBody.appendChild(pinInfo);
  const lensRow = document.createElement("div");
  lensRow.className = "adv-row";
  for (const [id, label] of [["forest", tr("산림 렌즈", "Forest lens")], ["farmland", tr("농경지 렌즈", "Farmland lens")], ["paddy", tr("논 렌즈", "Paddy lens")], ["developed", tr("시가지 렌즈", "Built-up lens")], ["elevation", tr("고도 렌즈", "Elevation lens")]]) {
    const b = lensButton(app, id, label);
    if (b) lensRow.appendChild(b);
  }
  cBody.appendChild(lensRow);
  function pin(k) {
    pinned = k;
    sb.setSelected(k);
    link.base(k ? domHighlight(k) : null, { frame: true });
    if (!k) { pinInfo.innerHTML = ""; return; }
    const n = dominant.get(k).length;
    const lens = LENS_OF[k] && app.lensById.get(LENS_OF[k]);
    pinInfo.innerHTML = `${tr(`<b>${esc(LAND_LABEL[k])}</b>이(가) 가장 큰 육각형 <b>${int(n)}</b>개 (육지 육각형의 ${pct(n / cells, 0)}), 전체 땅의 ${pct(share[k])}를 덮는다.`, `<b>${esc(LAND_LABEL[k])}</b> is the largest cover in <b>${int(n)}</b> hex${n === 1 ? "" : "es"} (${pct(n / cells, 0)} of land hexes) and covers ${pct(share[k])} of all land.`)}
      ${lens ? `<button type="button" class="adv-mini" data-lens="${lens.id}">${tr(`${esc(lens.name)} 렌즈 보기`, `Show the ${esc(lens.name)} lens`)}</button>` : ""}${frameBtn()}<button type="button" class="adv-mini" data-clear>${tr("지우기", "Clear")}</button>`;
  }
  pinInfo.addEventListener("click", (e) => {
    if (e.target.closest("[data-clear]")) pin(null);
    const l = e.target.closest("[data-lens]")?.dataset.lens;
    if (l) app.setLens(l);
  });

  // --- per state ------------------------------------------------------------------------------------------------
  const sBody = section(el, { title: tr("성·도의 땅", "Land by province"), note: tr("성·도마다 토지피복 구성. 아무 피복으로나 정렬하고, 올리면 테두리, 누르면 열린다.", "Each province's land-cover make-up. Sort by any cover; hover to outline a province, click to open it.") });
  const stRows = states.rows.filter((r) => LAND_KEYS.some((k) => fin(r.v[`land_${k}`])));
  const comp = (r) => `<span class="adv-minibar">${LAND_KEYS.map((k) => {
    const v = r.v[`land_${k}`];
    return fin(v) && v > 0 ? `<i style="width:${(v * 100).toFixed(2)}%;background:${LAND_COLOR[k]}" title="${esc(`${LAND_LABEL[k]} ${pct(v)}`)}"></i>` : "";
  }).join("")}</span>`;
  const domOf = (r) => LAND_KEYS.reduce((b, k) => ((r.v[`land_${k}`] ?? -1) > (r.v[`land_${b}`] ?? -1) ? k : b), LAND_KEYS[0]);
  let sortKey = "forest";
  const colsFor = (k) => [
    { key: "name", label: tr("성·도", "Province"), align: "l", width: "minmax(0,1.1fr)", value: (r) => r.name, text: (r) => r.name },
    { key: "comp", label: tr("땅", "Land"), align: "l", width: "minmax(0,1.6fr)", value: (r) => r.v[`land_${k}`], html: comp, title: tr(`${LAND_LABEL[k]} 순 정렬`, `Sort by ${LAND_LABEL[k]}`) },
    { key: "share", label: LAND_LABEL[k], value: (r) => r.v[`land_${k}`], html: (r) => `<span class="dot" style="background:${LAND_COLOR[k]}"></span>${pct(r.v[`land_${k}`], 0)}` },
    { key: "dom", label: tr("가장 큰 것", "Largest"), align: "l", width: "minmax(0,.9fr)", value: (r) => LAND_LABEL[domOf(r)], text: (r) => LAND_LABEL[domOf(r)] },
  ];
  const sortSeg = document.createElement("div");
  sortSeg.className = "adv-row";
  sBody.appendChild(sortSeg);
  segmented(sortSeg, {
    label: tr("정렬", "Sort by"), value: sortKey,
    options: LAND_KEYS.map((k) => ({ value: k, label: LAND_LABEL[k] })),
    onChange: (k) => { sortKey = k; table.setColumns(colsFor(k), { key: "share", dir: "desc" }); drawShape(); },
  });
  let shape = "table";
  segmented(sortSeg, { label: tr("보기", "View"), value: shape, options: [{ value: "table", label: tr("표", "Table") }, { value: "grid", label: tr("격자", "Grid") }], onChange: (v) => { shape = v; drawShape(); } });
  const tableHost = document.createElement("div");
  const gridHost = document.createElement("div");
  sBody.append(tableHost, gridHost);
  const table = createTable(tableHost, {
    caption: tr("성·도 토지피복", "Province land cover"), rank: true, maxHeight: 320, rows: stRows, columns: colsFor(sortKey), sort: { key: "share", dir: "desc" },
    onHover: (r) => link.hover(r ? rowsHighlight(states, [r]) : null),
    onClick: (r) => states.focus(r),
  });
  // Small multiples: one donut per state, sorted by the chosen cover.
  let grid = null;
  function drawShape() {
    tableHost.hidden = shape !== "table";
    gridHost.hidden = shape !== "grid";
    if (shape !== "grid") return;
    gridHost.innerHTML = "";
    const sorted = [...stRows].sort((a, b) => (b.v[`land_${sortKey}`] ?? -1) - (a.v[`land_${sortKey}`] ?? -1));
    grid = smallMultiples(gridHost, {
      min: 92,
      items: sorted.map((r) => ({ key: r.key, label: r.v.abbr || r.key, sub: pct(r.v[`land_${sortKey}`], 0), row: r })),
      render: (cell, it) => donut(cell, {
        interactive: false, size: 62, thickness: 12,
        parts: LAND_KEYS.map((k) => ({ key: k, label: LAND_LABEL[k], value: it.row.v[`land_${k}`], color: LAND_COLOR[k] })),
        center: { big: pct(it.row.v[`land_${sortKey}`], 0), small: "" },
        ariaLabel: `${it.row.name}: ${LAND_KEYS.map((k) => `${LAND_LABEL[k]} ${pct(it.row.v[`land_${k}`], 0)}`).join(", ")}`,
      }),
      onHover: (it) => link.hover(it ? rowsHighlight(states, [it.row]) : null),
      onClick: (it) => states.focus(it.row),
    });
  }
  drawShape();

  // --- farming ----------------------------------------------------------------------------------------------------
  const fBody = section(el, { title: tr("농업", "Farming"), note: tr("GDP 가운데 농림어업의 비중이 큰 성·도(DOSE, 또는 세계은행 국가 비중)와, 논(관개 농지)이 가장 많은 성·도(ESA CCI).", "Provinces where agriculture, forestry and fishing make up the biggest share of GDP (DOSE, or the World Bank national share), and the provinces with the most paddy (irrigated cropland, ESA CCI).") });
  const fHost = document.createElement("div");
  let fm = "agri";
  segmented(fBody, { label: tr("지표", "Measure"), value: fm, options: [{ value: "agri", label: tr("1차 산업 비중", "Agriculture share") }, { value: "paddy", label: tr("논 비율", "Paddy share") }], onChange: (v) => { fm = v; drawFood(); } });
  fBody.appendChild(fHost);
  const paddyOf = new Map();
  app.loadLens("paddy").then((paddyLens) => {
    if (!paddyLens) return;
    const sum = new Map(), cnt = new Map();
    for (let i = 0; i < w.grid.size; i++) {
      const o = owner[i];
      const v = paddyLens.values[i];
      if (o >= 0 && fin(v)) { sum.set(o, (sum.get(o) || 0) + v); cnt.set(o, (cnt.get(o) || 0) + 1); }
    }
    for (const [o, s] of sum) paddyOf.set(o, s / cnt.get(o));
    if (fm === "paddy") drawFood();
  }, (err) => console.error(err)); // the ranking then stays empty
  function drawFood() {
    fHost.innerHTML = "";
    const f = fm === "agri" ? (r) => r.v.agri_share : (r) => paddyOf.get(r.ref) ?? null;
    const list = topBy(states.rows, f, { n: 12, min: 1e5 });
    barList(fHost, {
      rank: true, ariaLabel: tr("농업 순위", "Farming ranking"),
      rows: list.map((x) => ({ key: x.r.key, label: x.r.name, sub: x.r.v.country, value: x.v, text: pct(x.v), color: fm === "agri" ? "#7fbf3f" : "#b9d36a", row: x.r })),
      onHover: (r) => link.hover(r ? rowsHighlight(states, [r.row]) : null),
      onClick: (r) => states.focus(r.row),
    });
  }
  drawFood();

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["esa_cci_lc", "dose", "etopo"], [
    tr("토지피복은 ESA CCI 2020(300 m)을 약 2.4 km 간격으로 뽑은 것이라 작은 땅(골짜기의 논, 작은 마을)은 주변에 묻힌다.", "Land cover is ESA CCI 2020 (300 m) sampled about every 2.4 km, so small patches (valley paddies, small towns) disappear into their surroundings."),
    tr("관개 농지(등급 20)는 동아시아에서 대부분 논이지만 중국 북부의 관개 밭도 들어간다.", "Irrigated cropland (class 20) is mostly paddy in East Asia, but it also includes irrigated fields in northern China."),
    tr("시베리아의 낙엽송 숲은 '침엽수림(타이가)'으로, 몽골·내몽골의 스텝은 '초원'으로 분류된다.", "Siberia's larch forests are classed as needleleaf forest (taiga), and the steppe of Mongolia and Inner Mongolia as grassland."),
  ]));

  return {
    onMapHover(h) {
      const r = h.cell >= 0 ? states.rowAtCell(h.cell) : null;
      table.setHot(r ? r.key : null);
      if (shape === "grid") grid?.setHot(r ? r.key : null);
      if (h.cell >= 0 && owner[h.cell] >= 0) {
        let best = null, bv = 0;
        for (const k of LAND_KEYS) { const v = P[k]?.[h.cell] || 0; if (v > bv) { bv = v; best = k; } }
        sb.setHot(best);
      } else sb.setHot(null);
    },
    onEscape() {
      if (pinned) { pin(null); return true; }
      return false;
    },
  };
}
