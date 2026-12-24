// The games' rules (web/js/ext/play) on the real data of every map:  node --test tests/play.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

globalThis.location = { search: "?lang=en" };
globalThis.document = { documentElement: { lang: "en" } };
const { makeGrid } = await import("../web/js/hex.js");
const { makeInverse, distanceKm } = await import("../web/js/ext/play/geo.js");
const { makeDeck, seeded, METRICS, PIN_MAX, DUEL_MAX } = await import("../web/js/ext/play/questions.js");

const REGIONS = ["world", "neasia", "seasia", "southasia", "europe", "mideast", "africa"];
const load = (r, n) => JSON.parse(readFileSync(new URL(`../web/data/${r}/${n}.json`, import.meta.url)));
const maps = Object.fromEntries(REGIONS.map((r) => {
  const data = { world: load(r, "world"), cities: load(r, "cities"), nation: load(r, "nation") };
  const wonders = load(r, "wonders").wonders;
  return [r, { ...data, deck: makeDeck(data, { grid: makeGrid(data.world.grid) }, () => wonders) }];
}));
const dayOf = (k) => new Date(Date.UTC(2026, 11, 24 + k)).toISOString().slice(0, 10);
const ids = (rounds) => rounds.map((q) => (q.kind === "duel" ? `${q.metric}:${q.pair.map((c) => c.id)}` : q.target.id));

test("distances: Seoul to London is about 8,860 km", () => {
  assert.ok(Math.abs(distanceKm([126.98, 37.57], [-0.13, 51.51]) - 8860) < 30);
});

for (const r of REGIONS) {
  const { world, cities, deck } = maps[r];

  test(`${r}: map km turn back into lon/lat`, () => {
    const inv = makeInverse(world.region.proj);
    for (const c of cities) {
      const off = distanceKm(inv(c.x, c.y), [c.lon, c.lat]);
      assert.ok(off < 0.5, `${c.name_en} is ${off} km off`);
    }
  });

  test(`${r}: the daily challenge depends on the date only`, () => {
    const a = ids(deck.daily(r, "2026-12-24"));
    assert.deepEqual(a, ids(deck.daily(r, "2026-12-24")));
    assert.notDeepEqual(a, ids(deck.daily(r, "2026-12-25")));
  });

  test(`${r}: a week of daily challenges names no place twice`, () => {
    for (let d = 0; d < 7; d++) {
      const day = deck.daily(r, dayOf(d)), next = deck.daily(r, dayOf(d + 1));
      const named = (rounds) => rounds.filter((q) => q.kind !== "duel").map((q) => q.target.id);
      assert.ok(!named(day).some((id) => named(next).includes(id)));
    }
  });

  test(`${r}: 200 days of rounds are answerable, without repeats inside a day`, () => {
    for (let d = 0; d < 200; d++) {
      const rounds = [...deck.daily(r, dayOf(d)), ...deck.pinGame(seeded(`p${d}`)), ...deck.mysteryGame(seeded(`m${d}`))];
      const day = rounds.slice(0, 5).flatMap((q) => (q.kind === "duel" ? q.pair.map((c) => c.id) : [q.target.id]));
      assert.equal(new Set(day).size, day.length);
      for (const q of rounds) {
        if (q.kind === "duel") {
          const v = q.pair.map(METRICS[q.metric].value);
          assert.ok(v.every(Number.isFinite) && v[0] !== v[1]);
          assert.equal(deck.judgeDuel(q, v[0] > v[1] ? 0 : 1).points, DUEL_MAX);
          assert.equal(deck.judgeDuel(q, v[0] > v[1] ? 1 : 0).points, 0);
          continue;
        }
        const t = q.target, cell = q.kind === "area" ? t.cells[0] : t.cell;
        const hit = deck.judgePin(q, { x: t.x, y: t.y, cell });
        assert.equal(hit.points, PIN_MAX, `${q.name}: a perfect pin is worth everything`);
        const far = deck.judgePin(q, { x: t.x + (t.x > world.width / 2 ? -1 : 1) * world.width * 0.3, y: t.y, cell: -1 });
        assert.ok(far.km > 100 && far.points < PIN_MAX * 0.75);
        if (q.kind !== "mystery") continue;
        assert.ok(q.clues.length >= 4);
        for (const c of q.clues) {
          assert.ok(!/undefined|NaN|null|Infinity/.test(c), c);
          assert.ok(!c.toLowerCase().includes(t.name_en.toLowerCase()) || c.startsWith("The country"), `${t.name_en} gives itself away: ${c}`);
        }
      }
    }
  });
}

test("extra clues make a mystery worth less, never nothing", () => {
  const { deck } = maps.world;
  const q = deck.mysteryGame(seeded("x"))[0];
  let last = Infinity;
  for (; q.shown <= q.clues.length; q.shown++) {
    const now = deck.judgePin(q, { x: q.target.x, y: q.target.y, cell: q.target.cell }).points;
    assert.equal(now, deck.worthNow(q));
    assert.ok(now < last && now > 0);
    last = now;
  }
});
