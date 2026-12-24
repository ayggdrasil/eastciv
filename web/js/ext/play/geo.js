// Map km ↔ lon/lat and real distances. The map is an equal-area projection, so distances measured on it are wrong away
// from its standard lines (by up to a factor of two on the world map): the games undo the projection and measure
// on the sphere. `proj` is world.json region.proj; the formulas mirror pipeline/core/geo.py.

const R = 6371.0088;
const rad = Math.PI / 180;
const clamp1 = (v) => Math.max(-1, Math.min(1, v));

function albers({ lat1, lat2, lat0, lon0 }) {
  const n = (Math.sin(lat1 * rad) + Math.sin(lat2 * rad)) / 2;
  const c = Math.cos(lat1 * rad) ** 2 + 2 * n * Math.sin(lat1 * rad);
  const rho0 = (R * Math.sqrt(c - 2 * n * Math.sin(lat0 * rad))) / n;
  return (x, y) => {
    // A cone that opens south (n < 0) has rho < 0: flip both arguments so atan2 stays on the right branch.
    const s = Math.sign(n), dy = rho0 - y;
    const theta = Math.atan2(s * x, s * dy);
    const sin = (c - ((Math.hypot(x, dy) * n) / R) ** 2) / (2 * n);
    return [lon0 + theta / n / rad, Math.asin(clamp1(sin)) / rad];
  };
}

function equalEarth({ lon0 }) {
  const A1 = 1.340264, A2 = -0.081106, A3 = 0.000893, A4 = 0.003796, M = Math.sqrt(3) / 2;
  const slope = (t2, t6) => A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2);
  return (x, y) => {
    const Y = y / R;
    let t = Y;
    for (let k = 0; k < 12; k++) {
      const t2 = t * t, t6 = t2 ** 3;
      const d = (t * (A1 + A2 * t2 + t6 * (A3 + A4 * t2)) - Y) / slope(t2, t6);
      t -= d;
      if (Math.abs(d) < 1e-12) break;
    }
    const t2 = t * t, t6 = t2 ** 3;
    return [lon0 + (M * (x / R) * slope(t2, t6)) / Math.cos(t) / rad, Math.asin(clamp1(Math.sin(t) / M)) / rad];
  };
}

/** (x, y) map km → [lon, lat]. Longitudes may come back wrapped (e.g. 185 for 175° W); distanceKm does not mind. */
export function makeInverse(proj) {
  const inv = proj.kind === "equal_earth" ? equalEarth(proj) : albers(proj);
  return (x, y) => inv(x + proj.x0, proj.y0 - y);
}

/** Great-circle distance between two [lon, lat] points. */
export function distanceKm([lon1, lat1], [lon2, lat2]) {
  const h = Math.sin(((lat2 - lat1) * rad) / 2) ** 2
    + Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(((lon2 - lon1) * rad) / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
}
