// The advisors' data model: two "levels" (provinces and cities) of rows with typed fields, plus the links between
// rows and the hex map (row → highlight, cell → row). Built once from app.data.
//
//   level = {id, label, noun, rows: [row], fields: [field], field(key), value(row, key),
//            highlight(rows, opts) → app.state.highlight, rowAtCell(cell) → row | null, focus(row), byKey: Map}
//   row   = {key, name, sub, level, ref, v: {fieldKey: value}}
//   field = {key, label, format, unit, higher_is, source, description, lens?, group, derived?}
import { fin, ratio } from "./util.js";

const LAND_KEYS = ["forest", "crop", "pasture", "grass", "shrub", "wetland", "developed"];
export const LAND_LABEL = {
  forest: "산림", crop: "농경지", pasture: "농경·자연 혼합", grass: "초원", shrub: "관목·사막", wetland: "습지", developed: "시가지",
};
export const LAND_COLOR = {
  forest: "#3f7a3a", crop: "#d2c457", pasture: "#93b852", grass: "#b9b06a", shrub: "#c9a874", wetland: "#4f9a86", developed: "#9a8f9e",
};
export { LAND_KEYS };

import { COUNTRY_SHORT, REGION_TEXT } from "../../../region.js";
export { COUNTRY_SHORT, REGION_TEXT };

export function buildData(app) {
  const { cities = [], states = [], nation = {}, resources, sources = [] } = app.data;
  const w = app.w;
  const grid = w.grid;
  const owner = w.raw.owner;
  const n = grid.size;

  const stateCells = new Map();
  for (let i = 0; i < n; i++) {
    const o = owner[i];
    if (!(o >= 0)) continue;
    if (!stateCells.has(o)) stateCells.set(o, []);
    stateCells.get(o).push(i);
  }
  const cellMetro = new Map();
  for (let k = cities.length - 1; k >= 0; k--) for (const cell of cities[k].footprint || []) cellMetro.set(cell, cities[k]);
  for (const c of cities) if (c.cell != null) cellMetro.set(c.cell, c);

  const srcTitle = new Map(sources.map((s) => [s.id, s]));
  const nat = nation.nation || {};
  const vintage = nation.vintage || "";
  const F = (key, label, format, o = {}) => ({ key, label, format, unit: o.unit || null, higher_is: o.higher_is || "neutral", source: o.source || "", description: o.description || "", lens: o.lens || null, group: o.group || "경제", derived: !!o.derived });
  const Y = Object.fromEntries((nation.yields || []).map((y) => [y.key, y]));

  // --- resources by place ---------------------------------------------------------------------------------------
  const items = resources?.items || [];
  const typeById = new Map((resources?.types || []).map((t) => [t.id, t]));
  const mwByMetro = new Map();
  items.forEach((it) => {
    if (typeById.get(it.type)?.unit !== "MW" || !fin(it.value) || !it.cbsa) return;
    mwByMetro.set(it.cbsa, (mwByMetro.get(it.cbsa) || 0) + it.value);
  });

  const common = (o) => ({
    country: COUNTRY_SHORT[o.country] || o.country || null,
    population: o.population ?? null, growth: o.growth ?? null, gdp: o.gdp ?? o.yields?.gold ?? null,
    gdp_pc: o.gdp_per_capita ?? ratio(o.gdp ?? o.yields?.gold, o.population),
    y_food: o.yields?.food ?? null, y_production: o.yields?.production ?? null,
    y_science: o.yields?.science ?? null, y_culture: o.yields?.culture ?? null,
    science_pm: fin(o.yields?.science) && o.population > 0 ? (o.yields.science / o.population) * 1e6 : null,
    culture_pm: fin(o.yields?.culture) && o.population > 0 ? (o.yields.culture / o.population) * 1e6 : null,
    agri_share: o.sectors && o.gdp ? o.sectors.agriculture / o.gdp : null,
    industry_share: o.sectors && o.gdp ? o.sectors.industry / o.gdp : null,
    density: o.density ?? null,
  });
  const commonFields = (geoNote) => [
    F("country", "나라", "text", { group: "이름" }),
    F("population", "인구", "int", { unit: "명", source: geoNote === "city" ? "wup_cities" : "ghsl_pop", group: "사람", lens: "density",
      description: geoNote === "city" ? "2025년 도시권 인구 (UN WUP 2025)." : "2025년 거주 인구 (GHS-POP, 육각형 합)." }),
    F("growth", "인구 증감", "signed", { unit: geoNote === "city" ? "2020→2025" : "2015→2025", source: geoNote === "city" ? "wup_cities" : "ghsl_pop", group: "사람", lens: "growth",
      description: geoNote === "city" ? "2020→2025년 인구 변화 (UN WUP 2025 추계)." : "2015→2025년 인구 변화 (GHS-POP)." }),
    F("density", "인구 밀도", "float", { unit: "명/km²", group: "사람", lens: "density", description: "인구 ÷ 면적." }),
    F("gdp", "GDP (PPP)", "money", { unit: "PPP 달러", source: "kummu_gdp", description: `${Y.gold?.description || "GDP"}` }),
    F("gdp_pc", "1인당 GDP", "usd", { unit: "PPP 달러 / 명", higher_is: "good", source: "kummu_gdp", lens: "gdp_pc", description: "GDP ÷ 인구." }),
    F("y_food", "식량", "money", { unit: "PPP 달러", source: "dose", group: "산출량", description: Y.food?.description || "" }),
    F("y_production", "생산", "money", { unit: "PPP 달러", source: "dose", group: "산출량", description: Y.production?.description || "" }),
    F("y_science", "과학 (대학)", "int", { unit: "곳", source: "wikidata", group: "산출량", description: Y.science?.description || "" }),
    F("y_culture", "문화 (박물관)", "int", { unit: "곳", source: "wikidata", group: "산출량", description: Y.culture?.description || "" }),
    F("science_pm", "대학 / 100만 명", "float", { unit: "곳", source: "wikidata", group: "지식·문화", lens: "universities", description: "대학 수 ÷ 인구 × 100만." }),
    F("culture_pm", "박물관 / 100만 명", "float", { unit: "곳", source: "wikidata", group: "지식·문화", lens: "museums", description: "박물관 수 ÷ 인구 × 100만." }),
    F("agri_share", "1차 산업 비중", "pct", { unit: "GDP 중", source: "dose", lens: "agri_share", description: "GDP 중 농림어업 비중 (성·도 값)." }),
    F("industry_share", "2차 산업 비중", "pct", { unit: "GDP 중", source: "dose", lens: "industry_share", description: "GDP 중 광공업·건설 비중 (성·도 값)." }),
  ];

  // --- provinces ------------------------------------------------------------------------------------------------
  const stateRows = (Array.isArray(states) ? states : []).map((s, idx) => ({
    key: s.abbr, name: s.name, sub: COUNTRY_SHORT[s.country] || "", level: "states", ref: idx,
    v: {
      name: s.name, abbr: s.abbr, type: s.type || null, ...common(s), land_km2: s.area_km2 ?? null,
      ...Object.fromEntries(LAND_KEYS.map((k) => [`land_${k}`, s.land?.[k] ?? null])),
      energy_mw: s.energy ? s.energy.total : null,
    },
  }));
  const landFields = LAND_KEYS.map((k) => F(`land_${k}`, LAND_LABEL[k], "pct", { unit: "땅 중 비율", source: "esa_cci_lc", group: "땅", description: `땅 중 ${LAND_LABEL[k]}의 비율 (ESA CCI 2020, 육각형 평균).`, lens: k === "forest" ? "forest" : k === "developed" ? "developed" : k === "crop" ? "farmland" : null }));
  const energyField = F("energy_mw", "지도의 발전 설비", "mw", { unit: "MW", source: "wri_power", group: "에너지", description: "지도에 그린 발전소(유형별 기준 이상)의 설비용량 합. 전체 발전 설비용량이 아니다." });
  const states_ = makeLevel({
    id: "states", label: "성·도", noun: "성·도",
    rows: stateRows,
    fields: [F("name", "성·도", "text", { group: "이름" }), F("type", "종류", "text", { group: "이름" }), ...commonFields("state"),
      F("land_km2", "면적", "km2", { unit: "km²", group: "땅", derived: true }), ...landFields, energyField],
    highlight: (rows) => ({ states: new Set(rows.map((r) => r.ref)) }),
    rowAtCell: (cell) => (owner[cell] >= 0 ? stateRows[owner[cell]] || null : null),
    focus: (row) => app.selectState(row.ref, { fly: true }),
    cellsOf: (row) => stateCells.get(row.ref) || [],
  });

  // --- cities ---------------------------------------------------------------------------------------------------
  const metroRows = cities.map((c) => ({
    key: c.id, name: c.name, sub: `${(c.states || []).join("–")} · ${COUNTRY_SHORT[c.country] || ""}`, level: "metros", ref: c,
    v: {
      name: c.name, states: (c.states || []).join("–"), ...common(c), area_km2: c.area_km2 ?? null, built_km2: c.built_km2 ?? null,
      energy_mw: mwByMetro.get(c.id) ?? 0,
    },
  }));
  const metroByCity = new Map(metroRows.map((r) => [r.ref, r]));
  const metros = makeLevel({
    id: "metros", label: "도시", noun: "도시",
    rows: metroRows,
    fields: [F("name", "도시", "text", { group: "이름" }), F("states", "성·도", "text", { group: "이름" }), ...commonFields("city"),
      F("area_km2", "도시 면적", "km2", { unit: "km²", source: "wup_cities", group: "땅", description: "UN WUP 2025 도시 면적." }),
      F("built_km2", "건물이 덮은 땅", "km2", { unit: "km²", source: "wup_cities", group: "땅", description: "UN WUP 2025 건물 면적." }), energyField],
    highlight: (rows, o = {}) => {
      const cells = new Set();
      for (const r of rows) for (const c of r.ref.footprint || [r.ref.cell]) cells.add(c);
      return { cells, cities: rows.length <= (o.ringMax ?? 30) ? new Set(rows.map((r) => r.key)) : undefined };
    },
    rowAtCell: (cell) => { const c = cellMetro.get(cell); return c ? metroByCity.get(c) : null; },
    focus: (row) => app.selectCity(row.ref, { fly: true }),
    cellsOf: (row) => row.ref.footprint || [row.ref.cell],
  });

  return {
    app, nation, nat, vintage, countyVintage: "", countiesOffMap: 0,
    levels: { states: states_, metros, counties: null },
    stateCells, countyCells: new Map(), cellMetro, metroByCity,
    items, typeById,
    countries: nation.countries || [],
    source: (id) => srcTitle.get(id) || null,
  };
}

/** Kept for the views' imports (the US build shortened county names). */
export function shortCounty(name) {
  return String(name || "");
}

function makeLevel(def) {
  const fieldByKey = new Map(def.fields.map((f) => [f.key, f]));
  const byKey = new Map(def.rows.map((r) => [r.key, r]));
  return {
    ...def,
    byKey,
    field: (k) => fieldByKey.get(k) || null,
    value: (row, k) => row.v[k] ?? null,
    numericFields: () => def.fields.filter((f) => f.format !== "text"),
    addFields(list) {
      for (const f of list) {
        if (fieldByKey.has(f.key)) continue;
        def.fields.push(f);
        fieldByKey.set(f.key, f);
      }
    },
  };
}

// --- fields from files that load on demand ------------------------------------------------------------------------
const F4 = (key, label, format, o = {}) => ({ key, label, format, unit: o.unit || null, higher_is: o.higher_is || "neutral", source: o.source || "", description: o.description || "", lens: o.lens || null, group: o.group || "기타", derived: !!o.derived });

export async function extendData(data, names) {
  const app = data.app;
  const files = Object.fromEntries(await Promise.all(names.map(async (n) => [n, await app.loadData(n).catch(() => null)])));
  data.extended ??= new Set();
  for (const n of names) {
    if (data.extended.has(n) || !files[n]) continue;
    data.extended.add(n);
    try {
      if (n === "military") extendMilitary(data, files[n]);
      if (n === "districts") extendDistricts(data, files[n]);
      if (n === "disasters") extendDisasters(data, files[n]);
    } catch (err) {
      console.error(`advisors: could not add the ${n} columns`, err);
    }
  }
  return files;
}

function extendMilitary(data, mil) {
  const { states, metros } = data.levels;
  const count = (k) => {
    const m = new Map();
    for (const it of mil.installations || []) if (it[k]) m.set(it[k], (m.get(it[k]) || 0) + 1);
    return m;
  };
  const byState = count("state"), byMetro = count("cbsa");
  const f = F4("installations", "군사 기지", "int", { unit: "위키데이터 항목", source: "wikidata", group: "군사", description: "위키데이터에 실린 군사 기지 수. 완전한 목록이 아니다." });
  states.addFields([f]);
  metros.addFields([f, F4("encampment", "주둔지", "text", { source: "wikidata", group: "군사", description: mil.rule || "" })]);
  for (const r of states.rows) r.v.installations = byState.get(r.key) || 0;
  for (const r of metros.rows) {
    const c = mil.cities?.[r.key];
    r.v.installations = byMetro.get(r.key) || 0;
    r.v.encampment = c ? (c.tier === "fortress" ? "요새" : "주둔지") + (c.naval ? " (해군)" : "") : null;
  }
}

function extendDistricts(data, d) {
  const { metros } = data.levels;
  const cat = new Map((d.catalog || []).map((c) => [c.id, c]));
  metros.addFields([
    F4("city_type", "도시 유형", "text", { source: "natural_earth", group: "지구", description: `가장 점수가 높은 지구에서 온 배지. ${d.rule?.text || ""}` }),
    F4("districts", "지구", "text", { source: "natural_earth", group: "지구", description: "규칙을 통과한 지구 (점수 순)." }),
    F4("n_districts", "지구 수", "int", { group: "지구", description: "규칙을 통과한 지구의 수 (최대 5)." }),
  ]);
  for (const r of metros.rows) {
    const c = d.cities?.[r.key];
    r.v.city_type = c?.badge?.label ?? null;
    r.v.districts = c ? (c.districts || []).map((x) => cat.get(x.id)?.name || x.id).join(", ") || null : null;
    r.v.n_districts = c ? (c.districts || []).length : null;
  }
}

function extendDisasters(data, dz) {
  const { states } = data.levels;
  const q = dz.quakes || {};
  states.addFields([
    F4("quakes", "지진 (M5+)", "int", { unit: `${(q.years || []).join("–")}`, source: "usgs_quakes", group: "재해", higher_is: "bad", lens: "quakes", description: q.rule || "" }),
    F4("quakes_m6", "지진 (M6+)", "int", { unit: "회", source: "usgs_quakes", group: "재해", higher_is: "bad", description: "규모 6 이상." }),
    F4("quake_max", "최대 규모", "float", { unit: "규모", source: "usgs_quakes", group: "재해", higher_is: "bad", lens: "maxquake", description: "가장 강했던 지진의 규모." }),
  ]);
  for (const r of states.rows) {
    const s = q.states?.[r.key];
    r.v.quakes = s ? s.count : 0;
    r.v.quakes_m6 = s ? s.m6 : 0;
    r.v.quake_max = s?.max?.mag ?? null;
  }
}

/** The highlight for a set of rows of one level, with defaults (gold outline, other land dimmed when asked). */
export function rowsHighlight(level, rows, opts = {}) {
  if (!level || !rows || !rows.length) return null;
  const one = rows.length === 1 ? rows[0] : null;
  const label = opts.label ?? (one ? (one.level === "states" ? one.name : `${one.full || one.name}${one.sub ? `, ${one.sub}` : ""}`) : "");
  return { ...level.highlight(rows, opts), dimOthers: !!opts.dim, color: opts.color, label };
}
