// Undoes the packing of the files a map page starts from (tools/pack_start.py writes them).

/** start.json / start.en.json → {world, cities, nation, lenses}: the full files without what the first frame does not show
 *  (city details, World Bank tables, lens values) and with rivers simplified. */
export function unpackStart({ world, cities, nation, lenses }) {
  let h = 0;
  return { world: { ...world, elev: world.elev.map((d) => (h += d)), rivers: unpackRivers(world.rivers) }, cities, nation, lenses };
}

/** Packed rivers → world.json's [{rank, pts: [x, y, ...] in map km}]. */
export function unpackRivers({ unit, rivers }) {
  const per = Math.round(1 / unit); // dividing by a whole number gives back the exact decimals; multiplying by 0.1 would not
  return rivers.map(([rank, ...pts]) => {
    for (let k = 2; k < pts.length; k++) pts[k] += pts[k - 2];
    return { rank, pts: pts.map((v) => v / per) };
  });
}
