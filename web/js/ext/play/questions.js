// The games' rules, with no DOM: which places are asked, the clues, the pairs, and what an answer is worth.
// Everything random comes through a `rand` function, so a seed (the date) gives everyone the same daily challenge, in
// both languages: choices go by ids and numbers, never by names.
import { tr } from "../../i18n.js";
import { compact, money } from "../../format.js";
import { makeInverse, distanceKm } from "./geo.js";

export const PIN_MAX = 5000;
export const DUEL_MAX = 2500;
const FREE_CLUES = 2; // clues shown at the start of a mystery
const CLUE_FACTOR = [1, 0.85, 0.7, 0.55, 0.4]; // what the answer is worth after 0, 1, 2 … more clues
const HERITAGE_KM = 150;

/** A repeatable random source from a string: () → [0, 1). */
export function seeded(text) {
  let h = 1779033703 ^ text.length;
  for (let i = 0; i < text.length; i++) {
    h = Math.imul(h ^ text.charCodeAt(i), 3432918353);
    h = (h << 13) | (h >>> 19);
  }
  let a = h >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// --- head to head ------------------------------------------------------------------------------------------------
// Population growth is left out on purpose: the biggest falls are cities at war (Kyiv, Khartoum, Gaza).
// gap: how far apart the two values must be, [min, max] by level; a ratio, or a difference where `diff` is set.
const RATIO = [[1.6, 6], [1.3, 3], [1.12, 2]];
export const METRICS = {
  population: { weight: 3, gap: RATIO, value: (c) => c.population, show: compact, source: "UN WUP 2025",
    ask: tr("사람이 더 많이 사는 도시는?", "Which city has more people?") },
  north: { weight: 3, diff: true, gap: [[4, 20], [1.5, 10], [0.8, 5]], value: (c) => c.lat, source: "", hidden: true,
    show: (v) => `${Math.abs(v).toFixed(1)}° ${v >= 0 ? "N" : "S"}`,
    ask: tr("더 북쪽에 있는 도시는?", "Which city is farther north?") },
  gdp: { weight: 2, gap: RATIO, value: (c) => c.gdp, show: money, source: tr("Kummu 외, PPP 2024 (추정)", "Kummu et al., PPP 2024 (estimated)"),
    ask: tr("경제 규모(GDP)가 더 큰 도시는?", "Which city has the bigger economy (GDP)?") },
  gdp_per_capita: { weight: 2, gap: RATIO, value: (c) => c.gdp_per_capita, show: money, source: tr("Kummu 외, PPP 2024 (추정)", "Kummu et al., PPP 2024 (estimated)"),
    ask: tr("1인당 GDP가 더 높은 도시는?", "Which city has the higher GDP per person?") },
  density: { weight: 1, gap: RATIO, value: (c) => c.density, show: (v) => `${compact(v)} /km²`, source: "UN WUP 2025",
    ask: tr("더 빽빽하게 모여 사는 도시는?", "Which city is more crowded (people per km²)?") },
};
const METRIC_BAG = Object.keys(METRICS).flatMap((k) => Array(METRICS[k].weight).fill(k));

const COVER = {
  forest_deciduous: tr("활엽수림", "broadleaf forest"), forest_evergreen: tr("침엽수림", "needleleaf forest"),
  forest_mixed: tr("혼효림", "mixed forest"), scrub: tr("관목 지대", "scrubland"), grassland: tr("초원", "grassland"),
  pasture: tr("농경지와 자연이 섞인 땅", "farmland mixed with wild land"), cropland: tr("농경지", "cropland"),
  wetland: tr("습지", "wetland"), urban: tr("시가지", "built-up land"), barren: tr("사막이나 맨땅", "bare ground or desert"),
  ice: tr("만년설", "ice"), tundra: tr("툰드라", "tundra"),
};

function shuffle(list, rand) {
  const out = [...list];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}
const pick = (list, rand) => list[Math.floor(rand() * list.length)];

/**
 * The question source for one map. data: {world, cities, nation}, w: the prepared world (grid),
 * wonders(): the heritage list or null (it loads after the map).
 */
export function makeDeck({ world, cities, nation }, w, wonders = () => null) {
  const { grid } = w;
  const toLonLat = makeInverse(world.region.proj);
  const cellLonLat = (i) => toLonLat(grid.cx(i), grid.cy(i));
  const country = new Map(nation.countries.map((c) => [c.iso3, c]));
  const countryName = (iso) => country.get(iso)?.short || "";
  // Points halve about every 0.7 × this many km: far enough on a big map, strict on a small one.
  const reach = Math.hypot(world.width, world.height) / 18;

  // Cities people may know, best known first. Population alone would ask for places few outside their country have
  // heard of; a big economy, many museums and universities, and being the capital come much closer to fame.
  // Names two cities share are left out.
  const names = new Map();
  for (const c of cities) names.set(c.name_en || c.name, (names.get(c.name_en || c.name) || 0) + 1);
  const fameOf = (c) => Math.log(c.gdp || 1) + 0.8 * Math.log(1 + (c.yields?.culture || 0)) + 0.4 * Math.log(1 + (c.yields?.science || 0))
    + (c.capital && c.name === country.get(c.country)?.capital ? 1.6 : 0);
  const fameById = new Map(cities.map((c) => [c.id, fameOf(c)]));
  const fame = (c) => fameById.get(c.id);
  const known = cities
    .filter((c) => c.cell != null && (c.metro !== false || c.capital) && names.get(c.name_en || c.name) === 1
      && !/[\u0400-\u04ff]/.test(c.name + c.name_en)) // a few small towns only have a Cyrillic name in the source
    .sort((a, b) => fame(b) - fame(a) || (a.id < b.id ? -1 : 1));
  const n1 = Math.min(known.length, Math.max(30, Math.min(100, Math.round(known.length * 0.12))));
  const n2 = Math.min(known.length, Math.max(n1 + 20, Math.round(known.length * 0.35)));
  const n3 = Math.min(known.length, Math.max(n2, Math.round(known.length * 0.7)));
  const tiers = [known.slice(0, n1), known.slice(n1, n2), known.slice(n2, n3)].map((t) => (t.length ? t : known));

  // Whole areas: countries where the map has many, provinces where it has few.
  const byCountry = nation.countries.length >= 15;
  const areas = (() => {
    const list = byCountry
      ? nation.countries.map((c) => ({ id: `c:${c.iso3}`, name: c.short, sub: "", states: new Set(c.states), size: c.population }))
      : world.states.map((s, i) => ({ id: `s:${s.fips}`, name: s.name, sub: countryName(s.country), states: new Set([i]), size: 0 }));
    const ofState = new Map();
    for (const a of list) {
      a.cells = [];
      for (const s of a.states) ofState.set(s, a);
    }
    world.owner.forEach((s, i) => { if (s >= 0) ofState.get(s)?.cells.push(i); });
    const seen = new Map();
    for (const a of list) seen.set(a.name, (seen.get(a.name) || 0) + 1);
    return list.filter((a) => a.cells.length >= 2 && seen.get(a.name) === 1)
      .sort((a, b) => b.cells.length * Math.sqrt(b.size || 1) - a.cells.length * Math.sqrt(a.size || 1) || (a.id < b.id ? -1 : 1));
  })();
  const areaCut = Math.max(1, Math.round(areas.length * 0.4));
  for (const a of areas) {
    let sx = 0, sy = 0;
    for (const i of a.cells) { sx += grid.cx(i); sy += grid.cy(i); }
    sx /= a.cells.length;
    sy /= a.cells.length;
    const at = a.cells.reduce((best, i) => ((grid.cx(i) - sx) ** 2 + (grid.cy(i) - sy) ** 2 < (grid.cx(best) - sx) ** 2 + (grid.cy(best) - sy) ** 2 ? i : best));
    a.x = grid.cx(at);
    a.y = grid.cy(at);
  }

  // A city of the tier, by country first, so the countries with hundreds of cities do not crowd out the rest.
  function pickCity(tier, rand, used) {
    const groups = new Map();
    for (const c of tiers[tier]) {
      if (used.has(c.id)) continue;
      if (!groups.has(c.country)) groups.set(c.country, []);
      groups.get(c.country).push(c);
    }
    if (!groups.size) return pick(known, rand);
    const list = [...groups.values()];
    let r = rand() * list.reduce((s, g) => s + Math.sqrt(g.length), 0);
    for (const g of list) if ((r -= Math.sqrt(g.length)) <= 0) return pick(g, rand);
    return pick(list.at(-1), rand);
  }

  function cityRound(tier, rand, used, target = pickCity(tier, rand, used)) {
    used.add(target.id);
    return { kind: "city", max: PIN_MAX, target, name: target.name, sub: tier > 0 ? countryName(target.country) : "" };
  }
  function pickArea(hard, rand, used) {
    const pool = (hard ? areas.slice(areaCut) : areas.slice(0, areaCut)).filter((a) => !used.has(a.id));
    return pick(pool.length ? pool : areas, rand);
  }
  function areaRound(hard, rand, used, target = pickArea(hard, rand, used)) {
    used.add(target.id);
    return { kind: "area", max: PIN_MAX, target, name: target.name, sub: target.sub };
  }
  function mysteryRound(tier, rand, used, target = pickCity(tier, rand, used)) {
    used.add(target.id);
    return { kind: "mystery", max: PIN_MAX, target, name: target.name, sub: countryName(target.country), clues: clues(target), shown: FREE_CLUES };
  }

  function duelRound(level, rand, used) {
    const pool = level < 2 ? tiers[0] : [...tiers[0], ...tiers[1]];
    const key = pick(METRIC_BAG, rand), m = METRICS[key];
    const [lo, hi] = m.gap[Math.min(level, m.gap.length - 1)];
    let best = null;
    for (let k = 0; k < 400; k++) {
      const a = pick(pool, rand), b = pick(pool, rand);
      const va = m.value(a), vb = m.value(b);
      if (a === b || va == null || vb == null || va === vb) continue;
      if (country.size > 2 && a.country === b.country) continue;
      const gap = m.diff ? Math.abs(va - vb) : Math.max(va, vb) / Math.min(va, vb);
      best ??= [a, b];
      if (gap < lo || gap > hi || used.has(a.id) || used.has(b.id)) continue;
      best = [a, b];
      break;
    }
    const pair = best || [pool[0], pool[1]];
    for (const c of pair) used.add(c.id);
    return { kind: "duel", max: DUEL_MAX, metric: key, pair, subs: pair.map((c) => countryName(c.country)), answer: m.value(pair[0]) > m.value(pair[1]) ? 0 : 1 };
  }

  // --- clues -------------------------------------------------------------------------------------------------------
  const isSea = (i) => world.water[i] === 1 || world.water[i] === 2;
  function ring(cell, steps) {
    const seen = new Set([cell]);
    let edge = [cell];
    for (let k = 0; k < steps; k++) {
      const next = [];
      for (const i of edge) for (let d = 0; d < 6; d++) {
        const j = grid.neighbour(i, d);
        if (j >= 0 && !seen.has(j)) { seen.add(j); next.push(j); }
      }
      edge = next;
    }
    return { all: [...seen], edge };
  }
  function seaKm(cell) {
    for (let k = 1; k < 80; k++) if (ring(cell, k).edge.some(isSea)) return k * grid.W;
    return Infinity;
  }
  function clues(c) {
    const out = [];
    const nearly = (v, step) => (Math.round(v / step) * step).toLocaleString("en-US");
    out.push(tr(`인구는 약 ${compact(c.population)}명으로 이 지도의 도시 ${cities.length.toLocaleString("en-US")}곳 가운데 ${c.ranks.population}위입니다.`,
      `About ${compact(c.population)} people live here, #${c.ranks.population} of the ${cities.length.toLocaleString("en-US")} cities on this map.`));

    const land = ring(c.cell, 2).all.filter((i) => !world.water[i]);
    const cover = new Map(world.tables.cover.map((t) => [t.id, t.key]));
    const count = new Map();
    for (const i of land) {
      const k = cover.get(world.cover[i]);
      if (COVER[k] && k !== "urban") count.set(k, (count.get(k) || 0) + 1);
    }
    const main = [...count].sort((a, b) => b[1] - a[1])[0]?.[0];
    const close = ring(c.cell, 1).all.filter((i) => !world.water[i]);
    const elev = close.reduce((s, i) => s + world.elev[i], 0) / Math.max(1, close.length);
    const km = seaKm(c.cell);
    const where = km <= grid.W * 1.5 ? tr("바닷가에 있고", "It sits by the sea")
      : Number.isFinite(km) ? tr(`바다에서 약 ${nearly(km, 50)} km 떨어져 있고`, `It lies about ${nearly(km, 50)} km from the sea`)
        : tr("바다와 이어지지 않은 내륙에 있고", "It lies far inland");
    const high = elev < 50 ? tr("둘레 땅은 해수면과 비슷하게 낮고", "the land around it is barely above sea level")
      : tr(`둘레 땅의 평균 고도는 약 ${nearly(elev, 50)} m이고`, `the land around it averages about ${nearly(elev, 50)} m high`);
    out.push(main ? tr(`${where}, ${high}, 주로 ${COVER[main]}입니다.`, `${where}; ${high}, mostly ${COVER[main]}.`)
      : tr(`${where}, ${high}, 거의 다 시가지입니다.`, `${where}; ${high}, nearly all built up.`));

    out.push(tr(`${c.lat >= 0 ? "북위" : "남위"} ${Math.round(Math.abs(c.lat))}° 근처입니다.`, `It is near latitude ${Math.round(Math.abs(c.lat))}° ${c.lat >= 0 ? "north" : "south"}.`));

    const nat = country.get(c.country);
    if (c.gdp_per_capita && nat?.gdp_per_capita) {
      const x = (c.gdp_per_capita / nat.gdp_per_capita).toFixed(1);
      const serv = c.sectors && c.gdp ? Math.round((100 * c.sectors.services) / c.gdp) : null;
      out.push(tr(`1인당 GDP는 약 ${money(c.gdp_per_capita)}(PPP)로 그 나라 평균의 ${x}배${serv == null ? "입니다" : `, 경제의 ${serv}%가 서비스업입니다`}.`,
        `GDP per person is about ${money(c.gdp_per_capita)} (PPP), ${x}× its country's average${serv == null ? "" : `; services make up ${serv}% of the economy`}.`));
    }

    const own = [c.name, c.name_en].filter(Boolean).map((s) => s.toLowerCase());
    const here = [c.lon, c.lat];
    const sites = (wonders() || [])
      .map((s) => ({ s, d: distanceKm(here, toLonLat(s.x, s.y)) }))
      .filter(({ s, d }) => d <= HERITAGE_KM && !own.some((o) => `${s.name} ${s.name_en}`.toLowerCase().includes(o)))
      .sort((a, b) => a.d - b.d).slice(0, 2).map(({ s }) => s.name);
    out.push(sites.length ? tr(`${HERITAGE_KM} km 안의 세계유산: ${sites.join(" / ")}.`, `World Heritage within ${HERITAGE_KM} km: ${sites.join(" / ")}.`)
      : tr(`나라: ${countryName(c.country)}.`, `The country: ${countryName(c.country)}.`));
    if (sites.length) out.push(tr(`나라: ${countryName(c.country)}.`, `The country: ${countryName(c.country)}.`));
    return out;
  }

  // --- answers ----------------------------------------------------------------------------------------------------
  /** A pin at map km (x, y) in `cell`: {km, points, exact, near: {x, y}} (near: the point the distance is measured to). */
  function judgePin(round, { x, y, cell }) {
    const at = toLonLat(x, y);
    let km, near;
    if (round.kind === "area") {
      const inside = round.target.cells.includes(cell);
      near = { x: round.target.x, y: round.target.y };
      km = 0;
      if (!inside) {
        km = Infinity;
        for (const i of round.target.cells) {
          const d = distanceKm(at, cellLonLat(i));
          if (d < km) { km = d; near = { x: grid.cx(i), y: grid.cy(i) }; }
        }
        km = Math.max(1, km - grid.R); // from its edge, not from the middle of its nearest hex
      }
    } else {
      km = distanceKm(at, [round.target.lon, round.target.lat]);
      near = { x: round.target.x, y: round.target.y };
    }
    const exact = round.kind === "area" ? km === 0 : km <= grid.R * 1.5;
    const off = exact ? 0 : round.kind === "area" ? km : km - grid.R;
    const worth = round.kind === "mystery" ? CLUE_FACTOR[Math.min(round.shown - FREE_CLUES, CLUE_FACTOR.length - 1)] : 1;
    return { km, near, exact, points: Math.round(round.max * worth * Math.exp(-off / reach)) };
  }
  const judgeDuel = (round, choice) => ({ exact: choice === round.answer, points: choice === round.answer ? round.max : 0 });
  /** What a mystery is still worth with the clues shown now. */
  const worthNow = (round) => Math.round(round.max * CLUE_FACTOR[Math.min(round.shown - FREE_CLUES, CLUE_FACTOR.length - 1)]);

  return {
    tiers, areas, byCountry, judgePin, judgeDuel, worthNow, duelRound, toLonLat,
    /** The five rounds of `date` ("YYYY-MM-DD"). The named places walk through a shuffled list, a step a day, so none
     *  comes back before the list is through; the duels are drawn from the day's own seed. */
    daily(region, date) {
      const day = Math.floor(Date.parse(`${date}T00:00:00Z`) / 864e5);
      const step = (list, perDay) => {
        const days = Math.floor(list.length / perDay), k = ((day % days) + days) % days;
        const order = shuffle(list, seeded(`${region}|${Math.floor(day / days)}|${perDay}`));
        return order.slice(k * perDay, (k + 1) * perDay);
      };
      const rand = seeded(`${region}|${date}`);
      const [city, mystery] = step(tiers[0], 2), [area] = step(areas.slice(0, areaCut), 1);
      const used = new Set([city.id, mystery.id]);
      return [cityRound(0, rand, used, city), duelRound(0, rand, used), areaRound(false, rand, used, area), duelRound(1, rand, used), mysteryRound(0, rand, used, mystery)];
    },
    pinGame(rand, used = new Set()) {
      return [cityRound(0, rand, used), areaRound(false, rand, used), cityRound(1, rand, used), areaRound(true, rand, used), cityRound(2, rand, used)];
    },
    mysteryGame(rand, used = new Set()) {
      return [mysteryRound(0, rand, used), mysteryRound(0, rand, used), mysteryRound(1, rand, used)];
    },
  };
}

/** One square per round for the result line people share. */
export const mark = (points, max) => (points >= 0.8 * max ? "🟩" : points >= 0.4 * max ? "🟨" : points > 0 ? "🟧" : "⬛");
