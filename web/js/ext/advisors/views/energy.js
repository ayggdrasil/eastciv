// Energy & Resources advisor: the mapped power sites, mines and oil & gas plays.
import { REGION_TEXT } from "../../../region.js";
import { tr } from "../../../i18n.js";
import { esc, fin } from "../core/util.js";
import { fmtValue, mw, int, count3 } from "../core/fmt.js";
import { barList, shareBar, stackedBars, sizeLegend } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { section, tiles, chips, sourcesHtml } from "../core/view.js";
import { frameBox, focusPoint } from "../core/frame.js";
import { glyph } from "../../../ui/icon.js";

const GROUPS = [
  { id: "thermal", label: tr("화력·원자력", "Thermal and nuclear"), types: ["nuclear", "coal_plant", "gas_plant", "oil_plant", "geothermal"] },
  { id: "water", label: tr("수력", "Hydro"), types: ["hydro"] },
  { id: "renew", label: tr("풍력·태양광", "Wind and solar"), types: ["wind", "solar"] },
  { id: "mines", label: tr("광산", "Mines"), types: ["coal_mine", "gold", "diamond", "platinum", "nickel", "copper", "iron", "rare_earths", "uranium", "silver", "lead_zinc", "molybdenum", "mine"] },
  { id: "plays", label: tr("유전·가스전", "Oil and gas fields"), types: ["oil", "gas"] },
  { id: "agri", label: tr("농업", "Agriculture"), types: ["rice"] },
];

/** "12곳" / "12 sites". */
const nSites = (n) => tr(`${int(n)}곳`, `${int(n)} ${n === 1 ? "site" : "sites"}`);

export function mount(ctx) {
  const { app, data, el, link } = ctx;
  const res = app.data.resources;
  if (!res) {
    el.innerHTML = `<p class="adv-empty pad">${tr("resources.json이 없어 보여 줄 것이 없습니다.", "resources.json is not built, so there is nothing to show here.")}</p>`;
    return {};
  }
  const types = res.types;
  const typeById = new Map(types.map((t) => [t.id, t]));
  const items = res.items.map((it, i) => ({ ...it, idx: i, key: String(i) }));
  const nat = res.summary?.national || {};
  const isMW = (t) => typeById.get(t)?.unit === "MW";
  const mwTypes = types.filter((t) => t.unit === "MW");
  const states = app.data.states || [];
  const stateIdx = new Map(states.map((s, i) => [s.abbr, i]));
  // Draw groups in GROUPS order, plus any type the groups do not list.
  const listed = new Set(GROUPS.flatMap((g) => g.types));
  const groups = GROUPS.map((g) => ({ ...g, types: g.types.filter((t) => typeById.has(t)) })).filter((g) => g.types.length);
  const extra = types.filter((t) => !listed.has(t.id)).map((t) => t.id);
  if (extra.length) groups.push({ id: "other", label: tr("기타", "Other"), types: extra });

  const st = { on: new Set(types.map((t) => t.id)), min: 0, state: null };
  ctx.setShowResources(true);

  // --- headline -------------------------------------------------------------------------------------------------
  const totalMW = mwTypes.reduce((a, t) => a + (nat[t.id]?.value || 0), 0);
  const sites = mwTypes.reduce((a, t) => a + (nat[t.id]?.count || 0), 0);
  const top = el.appendChild(document.createElement("div"));
  top.innerHTML = tiles([
    { label: tr("지도의 발전 설비", "Mapped power"), value: mw(totalMW), sub: nSites(sites) },
    { label: tr("광산", "Mines"), value: int(groups.find((g) => g.id === "mines")?.types.reduce((a, t) => a + (nat[t]?.count || 0), 0) || 0), sub: tr("위키데이터", "Wikidata") },
    { label: tr("유전·가스전", "Oil and gas fields"), value: int((nat.oil?.count || 0) + (nat.gas?.count || 0)), sub: tr("위키데이터", "Wikidata") },
  ]) + `<p class="adv-callout">${esc(res.summary?.note || tr("지도에 그린 곳만의 합계.", "Totals of the mapped sites only."))}</p>`;

  // --- national mix ---------------------------------------------------------------------------------------------
  const mixBody = section(el, { title: tr("발전원 구성", "The power mix"), kicker: tr("기준 이상의 지도 발전소", "Mapped sites above thresholds"), note: tr(`지도에 그린 발전소의 설비용량을 유형별로. 작은 발전소는 지도에 없으므로 ${REGION_TEXT.group}의 전체 발전 설비가 <b>아니다</b>: 큰 발전소가 어디에 있고 무엇을 태우는지 보여 준다.`, `Capacity of the power sites on the map, by type. Small plants are not mapped, so this is <b>not</b> the total generating capacity of ${REGION_TEXT.group}: it shows where the large sites are and what they run on.`) });
  const mixParts = mwTypes.map((t) => ({ key: t.id, label: t.name, value: nat[t.id]?.value || 0, color: t.color, text: mw(nat[t.id]?.value), icon: glyph(t, 14) })).sort((a, b) => b.value - a.value);
  const mixHover = (p) => {
    if (!p) { link.hover(null); bubbles.setSelected(null); return; }
    const set = new Set(visible().filter((it) => it.type === p.key).map((it) => it.idx));
    link.hover({ resources: set, dimOthers: true });
    bubbles.setSelected(new Set(visible().filter((it) => it.type === p.key).map((it) => it.key)));
  };
  const solo = (typeId) => {
    const only = st.on.size === 1 && st.on.has(typeId);
    st.on = only ? new Set(types.map((t) => t.id)) : new Set([typeId]);
    typeChips.set(st.on);
    apply();
  };
  shareBar(mixBody, { parts: mixParts, legend: false, onHover: mixHover, onClick: (p) => solo(p.key) });
  const mixBars = barList(mixBody, {
    rows: mixParts.map((p) => ({ ...p, sub: nSites(nat[p.key]?.count || 0) })),
    onHover: mixHover, onClick: (p) => solo(p.key), ariaLabel: tr("유형별 설비용량", "Mapped capacity by type"),
  });

  // --- filters --------------------------------------------------------------------------------------------------
  const fBody = section(el, { title: tr("지도 거르기", "Filter the map"), note: tr("유형을 켜고 끕니다(Alt-클릭: 그것만). 지도는 지형을 어둡게 하고 발전소마다 설비용량 크기의 원을 그린다.", "Toggle types (Alt-click to show only one). The map dims the terrain and draws each power site as a circle sized by its capacity.") });
  const typeChips = chips(fBody, {
    label: tr("자원 유형", "Resource types"),
    items: groups.flatMap((g) => g.types.map((t) => {
      const ty = typeById.get(t);
      return { key: t, label: ty.name.replace(/ \(shale play\)/, ""), color: ty.color, icon: glyph(ty, 13), count: nat[t]?.count ?? null };
    })),
    onChange: (on) => { st.on = on; apply(); },
  });
  const quick = document.createElement("div");
  quick.className = "adv-row";
  quick.innerHTML = groups.map((g) => `<button type="button" class="adv-mini" data-g="${g.id}">${esc(g.label)}</button>`).join("") +
    `<button type="button" class="adv-mini" data-g="all">${tr("모두", "All")}</button><button type="button" class="adv-mini" data-g="none">${tr("없음", "None")}</button>`;
  fBody.appendChild(quick);
  quick.addEventListener("click", (e) => {
    const g = e.target.closest("[data-g]")?.dataset.g;
    if (!g) return;
    st.on = g === "all" ? new Set(types.map((t) => t.id)) : g === "none" ? new Set() : new Set(groups.find((x) => x.id === g).types);
    typeChips.set(st.on);
    apply();
  });
  const slider = document.createElement("div");
  slider.className = "adv-slider";
  slider.innerHTML = `<label><span>${tr("최소 크기", "Minimum size")}</span><input type="range" min="0" max="5000" step="100" value="0" aria-label="${tr("발전소 최소 설비용량 (MW)", "Minimum power-site capacity in MW")}"><b>${tr("모든 크기", "Any size")}</b></label>
    <p class="adv-note adv-min-note" hidden>${tr("최소값을 정하면 광산·유전·논은 숨겨진다: MW로 재지 않기 때문이다.", "With a minimum set, mines, oil and gas fields and rice paddies are hidden: they are not measured in MW.")}</p>`;
  fBody.appendChild(slider);
  const range = slider.querySelector("input");
  range.addEventListener("input", () => {
    st.min = +range.value;
    slider.querySelector("b").textContent = st.min ? `≥ ${int(st.min)} MW` : tr("모든 크기", "Any size");
    slider.querySelector(".adv-min-note").hidden = !st.min;
    apply();
  });
  const stateChip = document.createElement("div");
  stateChip.className = "adv-row adv-filterbar";
  fBody.appendChild(stateChip);
  stateChip.addEventListener("click", (e) => { if (e.target.closest("[data-clear-state]")) setState(null); });
  const legendBox = document.createElement("div");
  fBody.appendChild(legendBox);

  // --- top sites ------------------------------------------------------------------------------------------------
  const tBody = section(el, { title: tr("시설", "Sites"), note: tr("거르기를 통과한 지도의 모든 시설. 올리면 지도에서 찾고, 누르면 그곳으로 날아간다.", "Every mapped site that passes the filters. Hover to find it on the map; click to fly there.") });
  const sizeSort = (r) => (isMW(r.type) && fin(r.value) ? r.value : null);
  const table = createTable(tBody, {
    caption: tr("지도의 자원 시설", "Mapped resource sites"),
    search: tr("시설, 성·도, 운영사 검색", "Search sites, provinces, operators"),
    searchText: (r) => `${r.name} ${r.state || ""} ${r.detail || ""} ${typeById.get(r.type)?.name || ""}`,
    rank: true,
    columns: [
      { key: "name", label: tr("시설", "Site"), align: "l", width: "minmax(0,1.7fr)", value: (r) => r.name, html: (r) => `<span class="ic">${glyph(typeById.get(r.type), 13)}</span>${esc(r.name)}` },
      { key: "type", label: tr("유형", "Type"), align: "l", width: "minmax(0,1fr)", value: (r) => typeById.get(r.type)?.name, text: (r) => typeById.get(r.type)?.name.replace(/ \(shale play\)/, "") || r.type },
      { key: "state", label: tr("성·도", "Province"), align: "l", width: "64px", value: (r) => r.state, text: (r) => r.state || "–" },
      { key: "value", label: tr("크기", "Size"), width: "minmax(0,.95fr)", value: sizeSort, text: (r) => sizeText(r), title: tr("설비용량 순 (MW; 다른 단위는 뒤로)", "Sort by capacity (MW; other units sort last)") },
    ],
    rows: [],
    sort: { key: "value", dir: "desc" },
    maxHeight: 300,
    onHover: (r) => {
      link.hover(r ? { resources: new Set([r.idx]), dimOthers: true, label: r.name } : null);
      bubbles.setHot(r ? r.key : null);
    },
    onClick: (r) => flyTo(r),
  });
  function sizeText(r) {
    const t = typeById.get(r.type);
    if (!fin(r.value)) return "–";
    if (t?.unit === "MW") return mw(r.value);
    if (t?.unit === "% of hex") return `${int(r.value)}%`;
    return fmtValue("float", r.value);
  }
  function flyTo(r) {
    focusPoint(app, r.x, r.y, Math.min(app.cam.maxScale, Math.max(app.cam.scale, (app.cam.fitScale || 1) * 3.2)));
  }

  // --- per state ------------------------------------------------------------------------------------------------
  const sBody = section(el, { title: tr("성·도별 발전 설비", "Power by province"), note: tr("성·도마다 지도의 설비용량을 유형별로. 누르면 그 성·도로 거르고, 다시 누르면 풀린다.", "Mapped capacity per province, by type. Click a province to filter everything to it; click it again to clear.") });
  const stateRows = states
    .map((s, i) => ({ key: s.abbr, label: s.name, idx: i, parts: s.energy?.by_type || {}, total: s.energy?.total || 0, text: mw(s.energy?.total) }))
    .filter((r) => r.total > 0)
    .sort((a, b) => b.total - a.total);
  const stacks = stackedBars(sBody, {
    rows: stateRows, keys: mwTypes.map((t) => ({ key: t.id, label: t.name, color: t.color })), fmt: (v) => mw(v),
    ariaLabel: tr("성·도별 설비용량", "Mapped power capacity by province"),
    onHover: (x) => {
      if (!x) return link.hover(null);
      const sIdx = x.row.idx;
      const set = x.part ? new Set(items.filter((it) => it.state === x.row.key && it.type === x.part).map((it) => it.idx)) : undefined;
      link.hover({ states: new Set([sIdx]), resources: set, dimOthers: true, label: x.part ? `${x.row.label}: ${typeById.get(x.part)?.name || x.part}` : x.row.label });
    },
    onClick: (x) => setState(st.state === x.row.key ? null : x.row.key, true),
  });
  const noPower = states.filter((s) => !(s.energy?.total > 0)).map((s) => s.abbr);
  if (noPower.length) sBody.insertAdjacentHTML("beforeend", `<p class="adv-note">${tr(`지도에 그린 발전소가 없는 곳 ${noPower.length}곳.`, `Provinces with no mapped power plants: ${noPower.length}.`)}</p>`);

  // --- explainer ------------------------------------------------------------------------------------------------
  const eBody = section(el, { title: tr("기호의 뜻", "What the symbols mean"), note: tr("자원 유형마다 지도에 오르는 기준과 자료의 출처.", "Each resource type, the threshold a site must pass to be mapped, and where the data comes from.") });
  eBody.innerHTML = groups.map((g) => `<h4 class="adv-h4">${esc(g.label)}</h4>${g.types.map((t) => {
    const ty = typeById.get(t);
    const s = nat[t] || {};
    const src = data.source(ty.source);
    const total = fin(s.value) ? (ty.unit === "MW" ? mw(s.value) : "") : "";
    return `<div class="adv-explain" style="--cc:${esc(ty.color)}"><span class="ic">${glyph(ty, 22)}</span><div>
      <b>${esc(ty.name)}</b> <span class="sub">${tr(`지도에 ${int(s.count || 0)}곳`, `${int(s.count || 0)} on the map`)}${total ? ` · ${esc(total)}` : ""}${ty.unit === "MW" ? " · MW" : ""}</span>
      <p>${esc(ty.description)}</p><span class="src">${tr("출처:", "Source:")} ${esc(src ? `${src.title} (${src.vintage || src.publisher})` : ty.source)}</span></div></div>`;
  }).join("")}`).join("");

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["wri_power", "wikidata", "esa_cci_lc"], [
    tr("유형마다 기준 이상인 곳만 지도에 있다(석탄 3,000 MW, 수력 1,000 MW, 육각형마다 풍력 400 MW·태양광 300 MW 등). 합계는 나라의 전체 설비용량이 <b>아니다</b>.", "Only sites above each type's threshold are mapped (e.g. coal 3,000 MW, hydro 1,000 MW, wind 400 MW and solar 300 MW per hex), so totals are <b>not</b> a country's full capacity."),
    tr("WRI 데이터베이스는 2021년에 멈췄다: 그 뒤의 발전소, 특히 중국의 대규모 태양광·풍력은 빠져 있다.", "The WRI database stops in 2021: plants built since, especially China's huge solar and wind build-out, are missing."),
    tr("설비용량(MW)은 발전량이 아니다: 1,000 MW 태양광은 1,000 MW 원전보다 한 해에 훨씬 적게 만든다.", "Capacity (MW) is not output: a 1,000 MW solar farm generates far less in a year than a 1,000 MW nuclear plant."),
    tr("광산·유전·가스전은 위키데이터에 실린 곳만이라 크기 순위가 없고 나라마다 충실도가 다르다.", "Mines, oil fields and gas fields are only those listed on Wikidata, so they have no size ranking and coverage differs by country."),
  ]));

  // --- map ------------------------------------------------------------------------------------------------------
  const bubbles = ctx.bubbles("sites", {
    rMax: 24,
    tip: (b) => {
      const it = b.it, t = typeById.get(it.type);
      return `<b>${esc(it.name)}</b><br>${esc(t.name)} · <b>${esc(mw(it.value))}</b>${it.state ? ` · ${esc(it.state)}` : ""}${it.detail ? `<br><span class="sub">${esc(it.detail)}</span>` : ""}`;
    },
    onHover: (b) => table.setHot(b ? b.key : null),
    onClick: (b) => { table.setHot(b.key); flyTo(b.it); },
  });

  function visible() {
    return items.filter((it) => st.on.has(it.type) && (!st.min || (isMW(it.type) && fin(it.value) && it.value >= st.min)) && (!st.state || it.state === st.state));
  }

  function setState(abbr, fly = false) {
    st.state = abbr;
    stacks.setSelected(abbr);
    apply();
    if (abbr && fly) {
      const b = app.highlightBounds({ states: new Set([stateIdx.get(abbr)]) });
      if (b) frameBox(app, b, { pad: 30, maxScale: 2.6 });
    }
  }

  function apply() {
    const typesOn = st.min ? new Set([...st.on].filter(isMW)) : st.on;
    const all = typesOn.size === types.length && !st.min;
    ctx.setResourceFilter(all ? null : { types: new Set(typesOn), minValue: st.min || undefined });
    const vis = visible();
    table.setRows(vis);
    const mwVis = vis.filter((it) => isMW(it.type) && fin(it.value));
    const vMax = Math.max(1, ...items.filter((it) => isMW(it.type) && fin(it.value)).map((it) => it.value));
    bubbles.set(mwVis.map((it) => ({ key: it.key, x: it.x, y: it.y, value: it.value, color: typeById.get(it.type).color, it })), { vMax });
    const sIdx = st.state ? stateIdx.get(st.state) : null;
    link.base({ dimOthers: true, states: sIdx != null ? new Set([sIdx]) : undefined });
    stateChip.innerHTML = st.state
      ? `<span class="adv-fchip">${tr("성·도:", "Province:")} <b>${esc(states[sIdx]?.name || st.state)}</b> · ${nSites(vis.length)}<button type="button" data-clear-state aria-label="${tr("성·도 거르기 해제", "Clear the province filter")}">✕</button></span>`
      : "";
    const r = (v) => 24 * Math.sqrt(v / vMax);
    legendBox.innerHTML = sizeLegend([500, 2000, 8000].filter((v) => v <= vMax * 1.2), r, (v) => `${int(v)} MW`, tr("원의 넓이 = 설비용량", "Circle area = capacity"));
    mixBars.setSelected(st.on.size === 1 ? [...st.on][0] : null);
  }
  apply();

  return {
    onMapHover(h) {
      if (h.resource) {
        const it = items[res.items.indexOf(h.resource)];
        if (it) table.setHot(it.key);
      }
    },
    onEscape() {
      if (st.state) { setState(null); return true; }
      return false;
    },
    destroy() {},
  };
}
