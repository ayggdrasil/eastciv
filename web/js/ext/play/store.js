// What the games remember in this browser (localStorage): total points, bests, today's challenge, the day streak and
// the atlas of places found. Everything still works, unsaved, where storage is blocked.
import { tr } from "../../i18n.js";

const KEY = "eastciv.play";
const EMPTY = { xp: 0, sound: true, best: {}, daily: {}, run: { last: "", n: 0 }, atlas: {} };

function read() {
  try {
    const d = JSON.parse(localStorage.getItem(KEY));
    return d && typeof d === "object" ? { ...EMPTY, ...d } : structuredClone(EMPTY);
  } catch {
    return structuredClone(EMPTY);
  }
}
export const saved = read();
export function save() {
  try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch { /* private window or blocked storage */ }
}

const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
/** Today in the player's own calendar, "YYYY-MM-DD". */
export const today = () => iso(new Date());
const yesterday = () => { const d = new Date(); d.setDate(d.getDate() - 1); return iso(d); };

export const dailyDone = (region) => (saved.daily[region]?.date === today() ? saved.daily[region] : null);
/** Days in a row with a daily challenge finished, counting today's or yesterday's as still alive. */
export const dayStreak = () => (saved.run.last === today() || saved.run.last === yesterday() ? saved.run.n : 0);

/** The first finished daily of the day counts; later tries are for fun. */
export function recordDaily(region, result) {
  if (dailyDone(region)) return false;
  if (saved.run.last !== today()) saved.run = { last: today(), n: dayStreak() + 1 };
  saved.daily[region] = { date: today(), ...result };
  save();
  return true;
}

export const best = (region, game) => saved.best[`${region}:${game}`] || 0;
export function recordBest(region, game, score) {
  if (score <= best(region, game)) return false;
  saved.best[`${region}:${game}`] = score;
  save();
  return true;
}

export const atlas = (region) => Object.keys(saved.atlas[region] || {});
/** Add a place to the atlas; true when it is new. */
export function collect(region, id) {
  const a = (saved.atlas[region] ??= {});
  if (a[id]) return false;
  a[id] = 1;
  save();
  return true;
}

const RANKS = [
  [0, tr("나그네", "Wanderer")], [10000, tr("정찰병", "Scout")], [40000, tr("길잡이", "Pathfinder")], [100000, tr("항해사", "Navigator")],
  [250000, tr("지도 제작자", "Cartographer")], [600000, tr("대탐험가", "Grand Explorer")],
];
/** The rank for a point total: {level, name, next (name or null), from, to, share (0–1 of the way to the next)}. */
export function rankOf(xp) {
  const k = RANKS.findLastIndex(([at]) => xp >= at);
  const from = RANKS[k][0], up = RANKS[k + 1];
  return { level: k + 1, name: RANKS[k][1], next: up?.[1] ?? null, from, to: up?.[0] ?? from, share: up ? (xp - from) / (up[0] - from) : 1 };
}
