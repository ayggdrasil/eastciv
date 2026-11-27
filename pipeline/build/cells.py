"""Per-hex population (GHSL 2025 and 2015) and GDP (Kummu et al., PPP, 2024 and 2014), plus the 5′ grids that city
discs are measured on. Interim only: the lenses, provinces, cities and countries all sum these."""

from __future__ import annotations

import numpy as np

from ..core import npgeo
from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.paths import INTERIM
from ..core.region import LEGACY_RAW
from ..core.store import load_interim, save_interim

REQUIRES = ["_world", "ghsl_pop", "kummu_gdp"]
PRODUCES = ["_cells"]


def to_cells(grid, proj, arr, west, north, px):
    """Sum a north-up lon/lat grid onto hexes by pixel centre."""
    out = np.zeros(grid.size)
    for r0 in range(0, arr.shape[0], 300):
        block = arr[r0:r0 + 300]
        lon, lat = npgeo.lonlat_grid(west, north - r0 * px, px, block.shape)
        x, y = npgeo.project(proj, lon.ravel(), lat.ravel())
        cell = npgeo.cell_at(grid, x, y)
        v = np.nan_to_num(block.ravel().astype(np.float64))
        ok = (cell >= 0) & (v != 0)
        out += np.bincount(cell[ok], weights=v[ok], minlength=grid.size)
    return out


def build() -> None:
    w = load_interim("_world")
    gp = load_interim("ghsl_pop")
    kg = load_interim("kummu_gdp")
    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    pz = np.load(gp["npz"])
    kz = np.load(kg["npz"])
    pop = to_cells(grid, proj, pz["pop2025"], float(pz["west"]), float(pz["north"]), float(pz["px"]))
    pop15 = to_cells(grid, proj, pz["pop2015"], float(pz["west"]), float(pz["north"]), float(pz["px"]))
    gdp = to_cells(grid, proj, kz["gdp"], float(kz["west"]), float(kz["north"]), float(kz["px"]))
    gdp0 = to_cells(grid, proj, kz["gdp_base"], float(kz["west"]), float(kz["north"]), float(kz["px"]))
    owner = np.array(w["owner"])
    water = w["water"]
    # Bays and straits: GHSL people (and GDP) whose pixel centre falls in a water hex (Tokyo Bay, Osaka Bay, the Han
    # estuary) are moved to the neighbouring province hex holding the most people, so coastal cities keep them.
    # Later maps send them to the province whose land fills most of that water hex (on a coast shared by two countries,
    # Brunei's people stay in Brunei instead of joining Miri across the border); the first map keeps its rule.
    coast_prov = None
    if not LEGACY_RAW:
        rz = np.load(INTERIM / "_world_raster.npz")
        prov_r, km = rz["prov"], float(rz["km"])
        if "land" not in rz:
            raise SystemExit("_world_raster.npz has no land raster: rebuild world first")
        rr, cc = np.nonzero(prov_r)
        pc = npgeo.cell_at(grid, (cc + 0.5) * km, (rr + 0.5) * km)
        ok = pc >= 0
        P = int(prov_r.max()) + 1
        cnt = np.bincount(pc[ok].astype(np.int64) * P + prov_r[rr[ok], cc[ok]], minlength=grid.size * P).reshape(grid.size, P)
        coast_prov = cnt.argmax(axis=1) - 1  # -1: no province pixels in the hex
        coast_prov[cnt.max(axis=1) == 0] = -1
    best_cell = {}
    for j, o in enumerate(owner):
        if o >= 0 and (o not in best_cell or pop[j] > pop[best_cell[o]]):
            best_cell[int(o)] = j
    moved = 0.0
    for i in range(grid.size):
        if water[i] == 0 or (pop[i] <= 0 and gdp[i] <= 0):
            continue
        nb = [j for j in grid.neighbours(i) if owner[j] >= 0]
        if not nb and coast_prov is not None and coast_prov[i] >= 0 and best_cell.get(int(coast_prov[i]), -1) >= 0:
            nb = [best_cell[int(coast_prov[i])]]  # an atoll far from any land hex (the Maldives): the province's main hex
        if not nb:
            continue
        if coast_prov is not None and coast_prov[i] >= 0:
            same = [j for j in nb if owner[j] == coast_prov[i]]
            if not same:  # a two-ring search, still within the province
                ring2 = {k for j in grid.neighbours(i) for k in grid.neighbours(j)}
                same = [j for j in ring2 if owner[j] == coast_prov[i]]
            nb = same or nb
        j = max(nb, key=lambda j: pop[j])
        moved += pop[i]
        for arr in (pop, pop15, gdp, gdp0):
            arr[j] += arr[i]
            arr[i] = 0.0
    print(f"    {moved / 1e6:.1f} M people moved from water hexes to the neighbouring land hex")
    # Province totals. Later maps sum the grids by province outline (the 2 km raster) instead of by hex owner, so a city
    # across a river from another country's capital (Brazzaville, facing Kinshasa in the same 30 km hex) keeps its people.
    prov_tot = {}
    if not LEGACY_RAW:
        land_r = rz["land"]
        P = len(w["provinces"])
        owner_arr = np.asarray(owner)

        def to_provinces(arr, west, north, px):
            out = np.zeros(P)
            for r0 in range(0, arr.shape[0], 300):
                block = arr[r0:r0 + 300]
                lon, lat = npgeo.lonlat_grid(west, north - r0 * px, px, block.shape)
                v = np.nan_to_num(block.ravel().astype(np.float64))
                ok = v != 0
                x, y = npgeo.project(proj, lon.ravel()[ok], lat.ravel()[ok])
                v = v[ok]
                c, r = np.floor(x / km).astype(int), np.floor(y / km).astype(int)
                inr = (c >= 0) & (c < prov_r.shape[1]) & (r >= 0) & (r < prov_r.shape[0])
                k = np.full(len(v), -1)
                lnd = np.zeros(len(v), dtype=np.uint8)
                k[inr] = prov_r[r[inr], c[inr]].astype(int) - 1
                lnd[inr] = land_r[r[inr], c[inr]]
                cell = npgeo.cell_at(grid, x, y)
                has = cell >= 0
                own = np.full(len(v), -1)
                own[has] = owner_arr[cell[has]]
                # a pixel centre between outlines (coast, gaps) goes with its hex, unless it lies on foreign land
                miss = (k < 0) & (lnd != 1)
                k[miss] = own[miss]
                # ... and one in the sea off a water hex with the province whose coast fills that hex
                sea = (k < 0) & (lnd == 0) & has
                if coast_prov is not None:
                    k[sea] = coast_prov[cell[sea]]
                good = k >= 0
                out += np.bincount(k[good], weights=v[good], minlength=P)
            return out

        for name, arr, z in (("pop", "pop2025", pz), ("pop2015", "pop2015", pz), ("gdp", "gdp", kz), ("gdp_base", "gdp_base", kz)):
            prov_tot[name] = [round(float(v)) for v in to_provinces(z[arr], float(z["west"]), float(z["north"]), float(z["px"]))]
        print(f"    by province outline: population {sum(prov_tot['pop']) / 1e9:.3f} bn, GDP {sum(prov_tot['gdp']) / 1e12:.2f} T")
    ours = owner >= 0
    print(f"    population on our hexes {pop[ours].sum() / 1e9:.3f} bn (2015: {pop15[ours].sum() / 1e9:.3f} bn); "
          f"GDP {gdp[ours].sum() / 1e12:.2f} T int$ ({kg['year']}), {gdp0[ours].sum() / 1e12:.2f} T ({kg['base_year']})")
    # 5′ grids aligned with the GDP raster (GHSL 2.5′ cells summed 2 × 2) for city discs.
    p25 = pz["pop2025"]
    h, wd = (p25.shape[0] // 2) * 2, (p25.shape[1] // 2) * 2
    pop5 = p25[:h, :wd].reshape(h // 2, 2, wd // 2, 2).sum(axis=(1, 3))
    g5 = kz["gdp"]
    n = min(pop5.shape[0], g5.shape[0]), min(pop5.shape[1], g5.shape[1])
    path = INTERIM / "_cells.npz"
    np.savez_compressed(path, pop5=pop5[: n[0], : n[1]].astype(np.float32), gdp5=np.nan_to_num(g5[: n[0], : n[1]]).astype(np.float32),
                        west=float(kz["west"]), north=float(kz["north"]), px=float(kz["px"]))
    area = npgeo.hex_area_km2(grid.radius)
    save_interim("_cells", {
        "pop": [round(float(v)) for v in pop], "pop2015": [round(float(v)) for v in pop15],
        "gdp": [round(float(v)) for v in gdp], "gdp_base": [round(float(v)) for v in gdp0],
        "land_km2": [round(area * f, 1) for f in w["land_frac"]],
        "year": kg["year"], "base_year": kg["base_year"], "pop_years": [2015, 2025], "npz": str(path),
        "provinces": prov_tot or None,
    })
