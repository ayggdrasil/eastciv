// The small files the first frame is drawn from (tools/pack_start.py) say the same as the full data files, and every
// page asks for them, and for all start-up modules, right away:  node --test tests/start.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { gzipSync } from "node:zlib";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

globalThis.location = { search: "?lang=en" };
globalThis.document = { documentElement: { lang: "en" } };
const { unpackStart, unpackRivers } = await import("../web/js/start.js");
const { translateData } = await import("../web/js/i18n.js");

const WEB = fileURLToPath(new URL("../web/", import.meta.url));
const REGIONS = ["world", "neasia", "seasia", "southasia", "europe", "mideast", "africa"];
const text = (p) => readFileSync(join(WEB, p), "utf8");
const load = (r, n) => JSON.parse(text(`data/${r}/${n}.json`));

for (const r of REGIONS) {
  const en = load(r, "en");
  for (const lang of ["ko", "en"]) {
    const full = (n) => (lang === "en" ? translateData(load(r, n), en.strings, en.files?.[n]) : load(r, n));

    test(`${r}.${lang}: the start file matches the full data`, () => {
      const start = unpackStart(load(r, lang === "en" ? "start.en" : "start"));
      const { rivers, county, counties, ...world } = full("world");
      const { rivers: simple, ...packed } = start.world;
      assert.deepEqual(packed, world);
      assert.equal(simple.length, rivers.length);
      const near = world.grid.radius / 10 + 1; // simplified by a tenth of a hex, then rounded to 1 km
      simple.forEach((s, k) => {
        const p = rivers[k].pts;
        assert.equal(s.rank, rivers[k].rank);
        assert.ok(Math.hypot(s.pts[0] - p[0], s.pts[1] - p[1]) <= near && Math.hypot(s.pts.at(-2) - p.at(-2), s.pts.at(-1) - p.at(-1)) <= near);
      });

      const cities = full("cities");
      assert.equal(start.cities.length, cities.length);
      start.cities.forEach((c, k) => {
        for (const key of ["id", "name", "cell", "population"]) assert.ok(key in c, `${key} missing`);
        for (const key of Object.keys(c)) assert.deepEqual(c[key], cities[k][key]);
      });

      const nation = full("nation");
      for (const c of nation.countries) delete c.wb;
      assert.deepEqual(start.nation, nation);

      const lenses = full("lenses");
      for (const l of lenses.lenses) delete l.values;
      assert.deepEqual(start.lenses, lenses);
    });
  }

  test(`${r}: lens values and exact rivers`, () => {
    for (const l of load(r, "lenses").lenses) assert.deepEqual(load(r, `lens/${l.id}`), l.values, l.id);
    const exact = unpackRivers(load(r, "rivers"));
    assert.deepEqual(exact, load(r, "world").rivers.map(({ rank, pts }) => ({ rank, pts: pts.map((v) => v + 0) }))); // + 0: -0 is 0
  });
}

test("the world's first frame needs under 550 KB of data", () => {
  for (const f of ["start", "start.en"]) {
    const kb = gzipSync(text(`data/world/${f}.json`)).length / 1000;
    assert.ok(kb < 550, `${f}.json is ${Math.round(kb)} KB gzipped`);
  }
});

// Every module main.js needs before the first frame: its static imports, and snapshot.js, which main() waits for.
function startModules() {
  const seen = new Set();
  const visit = (file) => {
    if (seen.has(file)) return;
    seen.add(file);
    for (const [, spec] of readFileSync(file, "utf8").matchAll(/^\s*(?:import|export)\s[^;]*?from\s+"(\.[^"]+)"/gms)) visit(join(dirname(file), spec));
  };
  visit(join(WEB, "js/main.js"));
  visit(join(WEB, "js/render/snapshot.js"));
  return [...seen].map((f) => relative(WEB, f)).sort();
}

test("every page preloads the start-up modules and its own start file", () => {
  const modules = startModules();
  assert.ok(modules.length > 30);
  const pages = [["index.html", "world", "en"], ...REGIONS.flatMap((r) => [[`${r}.html`, r, "en"], [`${r}.ko.html`, r, "ko"]])];
  for (const [page, r, lang] of pages) {
    const html = text(page);
    const got = [...html.matchAll(/<link rel="modulepreload" href="([^"]+)">/g)].map((m) => m[1]).sort();
    assert.deepEqual(got, modules, page);
    const data = [...html.matchAll(/<link rel="preload" as="fetch" crossorigin href="([^"]+)">/g)].map((m) => m[1]);
    assert.deepEqual(data, [`data/${r}/start${lang === "en" ? ".en" : ""}.json`], page);
    assert.ok(existsSync(join(WEB, data[0])));
    // The loading screen is styled and in place before the stylesheet, so it shows without waiting for it.
    assert.ok(html.indexOf('id="loading"') < html.indexOf('rel="stylesheet"'), `${page}: loading screen first`);
  }
});
