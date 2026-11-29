// The advisors' data model: two "levels" (provinces and cities) of rows with typed fields, plus the links between
// rows and the hex map (row → highlight, cell → row). Built once from app.data.
//
//   level = {id, label, noun, rows: [row], fields: [field], field(key), value(row, key),
//            highlight(rows, opts) → app.state.highlight, rowAtCell(cell) → row | null, focus(row), byKey: Map}
//   row   = {key, name, sub, level, ref, v: {fieldKey: value}}
//   field = {key, label, format, unit, higher_is, source, description, lens?, group, derived?}
import { fin, ratio } from "./util.js";
import { tr } from "../../../i18n.js";

const LAND_KEYS = ["forest", "crop", "pasture", "grass", "shrub", "wetland", "developed"];
export const LAND_LABEL = {
  forest: tr("산림", "Forest"), crop: tr("농경지", "Cropland"), pasture: tr("농경·자연 혼합", "Farmland and wild mix"), grass: tr("초원", "Grassland"),
  shrub: tr("관목·사막", "Shrub and desert"), wetland: tr("습지", "Wetland"), developed: tr("시가지", "Built-up"),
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
  const F = (key, label, format, o = {}) => ({ key, label, format, unit: o.unit || null, higher_is: o.higher_is || "neutral", source: o.source || "", description: o.description || "", lens: o.lens || null, group: o.group || tr("경제", "Economy"), derived: !!o.derived });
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
    F("country", tr("나라", "Country"), "text", { group: tr("이름", "Name") }),
    F("population", tr("인구", "Population"), "int", { unit: tr("명", "people"), source: geoNote === "city" ? "wup_cities" : "ghsl_pop", group: tr("사람", "People"), lens: "density",
      description: geoNote === "city" ? tr("2025년 도시권 인구 (UN WUP 2025).", "Metro area population, 2025 (UN WUP 2025).") : tr("2025년 거주 인구 (GHS-POP, 육각형 합).", "Resident population, 2025 (GHS-POP, summed over hexes).") }),
    F("growth", tr("인구 증감", "Population change"), "signed", { unit: geoNote === "city" ? "2020→2025" : "2015→2025", source: geoNote === "city" ? "wup_cities" : "ghsl_pop", group: tr("사람", "People"), lens: "growth",
      description: geoNote === "city" ? tr("2020→2025년 인구 변화 (UN WUP 2025 추계).", "Population change, 2020→2025 (UN WUP 2025 estimate).") : tr("2015→2025년 인구 변화 (GHS-POP).", "Population change, 2015→2025 (GHS-POP).") }),
    F("density", tr("인구 밀도", "Population density"), "float", { unit: tr("명/km²", "people/km²"), group: tr("사람", "People"), lens: "density", description: tr("인구 ÷ 면적.", "Population ÷ area.") }),
    F("gdp", "GDP (PPP)", "money", { unit: tr("PPP 달러", "PPP dollars"), source: "kummu_gdp", description: `${Y.gold?.description || "GDP"}` }),
    F("gdp_pc", tr("1인당 GDP", "GDP per person"), "usd", { unit: tr("PPP 달러 / 명", "PPP dollars / person"), higher_is: "good", source: "kummu_gdp", lens: "gdp_pc", description: tr("GDP ÷ 인구.", "GDP ÷ population.") }),
    F("y_food", tr("식량", "Food"), "money", { unit: tr("PPP 달러", "PPP dollars"), source: "dose", group: tr("산출량", "Yields"), description: Y.food?.description || "" }),
    F("y_production", tr("생산", "Production"), "money", { unit: tr("PPP 달러", "PPP dollars"), source: "dose", group: tr("산출량", "Yields"), description: Y.production?.description || "" }),
    F("y_science", tr("과학 (대학)", "Science (universities)"), "int", { unit: tr("곳", "places"), source: "wikidata", group: tr("산출량", "Yields"), description: Y.science?.description || "" }),
    F("y_culture", tr("문화 (박물관)", "Culture (museums)"), "int", { unit: tr("곳", "places"), source: "wikidata", group: tr("산출량", "Yields"), description: Y.culture?.description || "" }),
    F("science_pm", tr("대학 / 100만 명", "Universities per million"), "float", { unit: tr("곳", "places"), source: "wikidata", group: tr("지식·문화", "Knowledge and culture"), lens: "universities", description: tr("대학 수 ÷ 인구 × 100만.", "Universities ÷ population × 1 million.") }),
    F("culture_pm", tr("박물관 / 100만 명", "Museums per million"), "float", { unit: tr("곳", "places"), source: "wikidata", group: tr("지식·문화", "Knowledge and culture"), lens: "museums", description: tr("박물관 수 ÷ 인구 × 100만.", "Museums ÷ population × 1 million.") }),
    F("agri_share", tr("1차 산업 비중", "Agriculture share"), "pct", { unit: tr("GDP 중", "of GDP"), source: "dose", lens: "agri_share", description: tr("GDP 중 농림어업 비중 (성·도 값).", "Share of GDP from farming, forestry and fishing (province value).") }),
    F("industry_share", tr("2차 산업 비중", "Industry share"), "pct", { unit: tr("GDP 중", "of GDP"), source: "dose", lens: "industry_share", description: tr("GDP 중 광공업·건설 비중 (성·도 값).", "Share of GDP from mining, manufacturing and construction (province value).") }),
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
  const landFields = LAND_KEYS.map((k) => F(`land_${k}`, LAND_LABEL[k], "pct", { unit: tr("땅 중 비율", "of land"), source: "esa_cci_lc", group: tr("땅", "Land"), description: tr(`땅 중 ${LAND_LABEL[k]}의 비율 (ESA CCI 2020, 육각형 평균).`, `Share of the land that is ${LAND_LABEL[k].toLowerCase()} (ESA CCI 2020, averaged over hexes).`), lens: k === "forest" ? "forest" : k === "developed" ? "developed" : k === "crop" ? "farmland" : null }));
  const energyField = F("energy_mw", tr("지도의 발전 설비", "Power capacity on the map"), "mw", { unit: "MW", source: "wri_power", group: tr("에너지", "Energy"), description: tr("지도에 그린 발전소(유형별 기준 이상)의 설비용량 합. 전체 발전 설비용량이 아니다.", "Total capacity of the power plants drawn on the map (above a cutoff for each type). Not the full national capacity.") });
  const states_ = makeLevel({
    id: "states", label: tr("성·도", "Provinces"), noun: tr("성·도", "province"),
    rows: stateRows,
    fields: [F("name", tr("성·도", "Province"), "text", { group: tr("이름", "Name") }), F("type", tr("종류", "Type"), "text", { group: tr("이름", "Name") }), ...commonFields("state"),
      F("land_km2", tr("면적", "Area"), "km2", { unit: "km²", group: tr("땅", "Land"), derived: true }), ...landFields, energyField],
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
    id: "metros", label: tr("도시", "Cities"), noun: tr("도시", "city"),
    rows: metroRows,
    fields: [F("name", tr("도시", "City"), "text", { group: tr("이름", "Name") }), F("states", tr("성·도", "Provinces"), "text", { group: tr("이름", "Name") }), ...commonFields("city"),
      F("area_km2", tr("도시 면적", "City area"), "km2", { unit: "km²", source: "wup_cities", group: tr("땅", "Land"), description: tr("UN WUP 2025 도시 면적.", "City area (UN WUP 2025).") }),
      F("built_km2", tr("건물이 덮은 땅", "Built-up land"), "km2", { unit: "km²", source: "wup_cities", group: tr("땅", "Land"), description: tr("UN WUP 2025 건물 면적.", "Area covered by buildings (UN WUP 2025).") }), energyField],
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
const F4 = (key, label, format, o = {}) => ({ key, label, format, unit: o.unit || null, higher_is: o.higher_is || "neutral", source: o.source || "", description: o.description || "", lens: o.lens || null, group: o.group || tr("기타", "Other"), derived: !!o.derived });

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
  const f = F4("installations", tr("군사 기지", "Military bases"), "int", { unit: tr("위키데이터 항목", "Wikidata entries"), source: "wikidata", group: tr("군사", "Military"), description: tr("위키데이터에 실린 군사 기지 수. 완전한 목록이 아니다.", "Number of military bases listed on Wikidata. Not a complete list.") });
  states.addFields([f]);
  metros.addFields([f, F4("encampment", tr("주둔지", "Encampment"), "text", { source: "wikidata", group: tr("군사", "Military"), description: mil.rule || "" })]);
  for (const r of states.rows) r.v.installations = byState.get(r.key) || 0;
  for (const r of metros.rows) {
    const c = mil.cities?.[r.key];
    r.v.installations = byMetro.get(r.key) || 0;
    r.v.encampment = c ? (c.tier === "fortress" ? tr("요새", "Fortress") : tr("주둔지", "Encampment")) + (c.naval ? tr(" (해군)", " (naval)") : "") : null;
  }
}

function extendDistricts(data, d) {
  const { metros } = data.levels;
  const cat = new Map((d.catalog || []).map((c) => [c.id, c]));
  metros.addFields([
    F4("city_type", tr("도시 유형", "City type"), "text", { source: "natural_earth", group: tr("지구", "Districts"), description: tr(`가장 점수가 높은 지구에서 온 배지. ${d.rule?.text || ""}`, `Badge from the highest-scoring district. ${d.rule?.text || ""}`) }),
    F4("districts", tr("지구", "Districts"), "text", { source: "natural_earth", group: tr("지구", "Districts"), description: tr("규칙을 통과한 지구 (점수 순).", "Districts that pass the rule (by score).") }),
    F4("n_districts", tr("지구 수", "Number of districts"), "int", { group: tr("지구", "Districts"), description: tr("규칙을 통과한 지구의 수 (최대 5).", "Number of districts that pass the rule (up to 5).") }),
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
    F4("quakes", tr("지진 (M5+)", "Earthquakes (M5+)"), "int", { unit: `${(q.years || []).join("–")}`, source: "usgs_quakes", group: tr("재해", "Hazards"), higher_is: "bad", lens: "quakes", description: q.rule || "" }),
    F4("quakes_m6", tr("지진 (M6+)", "Earthquakes (M6+)"), "int", { unit: tr("회", "quakes"), source: "usgs_quakes", group: tr("재해", "Hazards"), higher_is: "bad", description: tr("규모 6 이상.", "Magnitude 6 or higher.") }),
    F4("quake_max", tr("최대 규모", "Largest magnitude"), "float", { unit: tr("규모", "magnitude"), source: "usgs_quakes", group: tr("재해", "Hazards"), higher_is: "bad", lens: "maxquake", description: tr("가장 강했던 지진의 규모.", "Magnitude of the strongest quake.") }),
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
