"""The map itself: hex grid, land/water, relief, land cover, provinces, rivers.

Also saves interim "_world" (grid + projection + per-cell owner/water/cover/pct) so the other builders can drop their
data onto the same hexes. Outlines are rasterised (rasterio) at 2 km and the hexes sample that raster.
"""

from __future__ import annotations

import math
from collections import Counter

import numpy as np

from ..core import npgeo
from ..core.geo import MapProjection
from ..core.hexgrid import SQRT3, HexGrid
from ..core.region import ALBERS, COUNTRIES, EQUAL_EARTH, EN, FOREIGN_NOTE, GROUP, HEX_KM, ID, ISO3, MARGIN_KM as _MARGIN_KM, NAME, PEDIA, PROJECTION_KO, SHORT
from ..core.region import FOREIGN_PROVINCES
from ..core.store import load_interim, save_interim, write_web
from .regions import load_provinces

REQUIRES = ["natural_earth", "etopo", "esa_cci_lc"]
PRODUCES = ["_world", "world.json"]

HEX_RADIUS_KM = HEX_KM
MARGIN_KM = _MARGIN_KM
RASTER_KM = 2.0

WATER, FOREIGN = -1, -2

LAND, OCEAN, COAST, LAKE = range(4)
TIDAL_SEA_SHARE = 0.5
COAST_DEPTH_M = -200
WATER_TABLE = [
    {"id": LAND, "name": "육지", "rule": "육각형의 표본점 7개(중심 + 6개) 중 4개 이상이 Natural Earth 국가·행정구역 경계 안에 있으면 육지. 단, 중심이 바다이고 ETOPO1 평균 고도가 해수면 이하이거나 표본의 절반 이상이 해수면 아래이면 바다로 남는다."},
    {"id": OCEAN, "name": "대양", "color": "#1b4266", "rule": "수심 200 m보다 깊고 육지에 붙어 있지 않은 바다."},
    {"id": COAST, "name": "연안", "color": "#2d6d97", "rule": "육지 육각형에 닿아 있거나 수심 200 m보다 얕은 바다 (ETOPO1 평균)."},
    {"id": LAKE, "name": "호수", "color": "#3a80b0", "rule": "표본점 대부분이 육지 밖이고 Natural Earth 1:10m 호수 표본이 바다 표본보다 많거나 해수면보다 높은 물 육각형."},
]
WATER_NOTE = (
    "Natural Earth 1:10m 국가·행정구역 경계를 2 km 격자로 래스터화한 뒤 각 육각형의 7개 표본점을 읽는다. 해수면보다 높은데도 "
    "바다로 남은 육각형은 이웃 6개 중 4개 이상이 육지이면 육지로 바꾸고 이웃의 다수 소유를 따른다. 바다 육각형의 고도는 "
    "해수면 아래 ETOPO1 표본의 평균(수심)이다."
)

FLAT, HILLS, MOUNTAINS, PEAKS = range(4)
LAND_MIN_ALT_M = -100
RELIEF_TABLE = [
    {"id": FLAT, "name": "평지", "rule": "육각형 안 고도의 표준편차 85 m 미만."},
    {"id": HILLS, "name": "구릉", "rule": "고도 표준편차 85 m 이상."},
    {"id": MOUNTAINS, "name": "산악", "rule": "고도 표준편차 260 m 이상, 또는 평균 고도 2,300 m 이상."},
    {"id": PEAKS, "name": "고산", "rule": "평균 고도 2,700 m 이상 (고산 지대)."},
]
RELIEF_NOTE = (
    "ETOPO1 표본(약 7-9 km 간격, 육각형당 30개 안팎) 가운데 고도 -100 m 이상인 것으로 계산한다. 아래쪽 60%의 표본이 평탄한 "
    "저지(400 m 미만, 높이 차 60 m 미만)인 육각형은 한 단계 낮춘다(산기슭이 걸친 분지·평야). 물 육각형은 언제나 평지."
)

URBAN_MIN_SHARE = 0.20
# ESA CCI LCCS class → internal group
G_NONE, G_CROP, G_IRR, G_MOSAIC_CROP, G_BL_EVER, G_BL_DEC, G_NL_EVER, G_NL_DEC, G_MIXED, G_MOS_TREE, G_MOS_HERB, \
    G_SHRUB, G_GRASS, G_LICHEN, G_SPARSE, G_WET, G_URBAN, G_BARE, G_WATER, G_ICE = range(20)
NG = 20
LCCS = {10: G_CROP, 11: G_CROP, 12: G_CROP, 20: G_IRR, 30: G_CROP, 40: G_MOSAIC_CROP, 50: G_BL_EVER, 60: G_BL_DEC,
        61: G_BL_DEC, 62: G_BL_DEC, 70: G_NL_EVER, 71: G_NL_EVER, 72: G_NL_EVER, 80: G_NL_DEC, 81: G_NL_DEC, 82: G_NL_DEC,
        90: G_MIXED, 100: G_MOS_TREE, 110: G_MOS_HERB, 120: G_SHRUB, 121: G_SHRUB, 122: G_SHRUB, 130: G_GRASS,
        140: G_LICHEN, 150: G_SPARSE, 151: G_SPARSE, 152: G_SPARSE, 153: G_SPARSE, 160: G_WET, 170: G_WET, 180: G_WET,
        190: G_URBAN, 200: G_BARE, 201: G_BARE, 202: G_BARE, 210: G_WATER, 220: G_ICE}
LUT = np.zeros(256, dtype=np.int64)
for k, v in LCCS.items():
    LUT[k] = v

COVER = [
    (1, "forest_deciduous", "활엽수림", "#4f7a35", [50, 60, 61, 62], "산림이 가장 큰 무리이고 그중 활엽수(낙엽·상록 활엽, 50-62)가 가장 많다."),
    (2, "forest_evergreen", "침엽수림 (타이가)" if ID == "neasia" else "침엽수림", "#2f5a3a", [70, 71, 72, 80, 81, 82], "산림이 가장 큰 무리이고 침엽수(상록 70-72, 낙엽송 같은 낙엽 침엽 80-82)가 가장 많다."),
    (3, "forest_mixed", "혼효림", "#43703f", [90, 100], "산림이 가장 큰 무리이고 혼효림(90)이나 나무가 절반 넘는 모자이크(100)가 가장 많다."),
    (4, "scrub", "관목·사막", "#c9b07a", [120, 121, 122, 150, 151, 152, 153], "관목지(120-122)와 식생이 드문 땅(150-153)이 가장 큰 무리: 사막 주변, 고원 초원의 메마른 땅."),
    (5, "grassland", "초원", "#a9b35a", [110, 130], "초지(130)와 풀이 절반 넘는 모자이크(110)가 가장 큰 무리: 스텝과 목초지." if ID != "neasia" else "초지(130)와 풀이 절반 넘는 모자이크(110)가 가장 큰 무리: 몽골·내몽골의 스텝."),
    (6, "pasture", "농경·자연 혼합지", "#8fb04e", [40], "자연 식생이 절반 넘는 농경 모자이크(40)가 가장 큰 무리."),
    (7, "cropland", "농경지", "#c2b84e", [10, 11, 12, 20, 30], "농경지(천수답 10-12, 관개 20, 농경 우세 모자이크 30)가 가장 큰 무리."),
    (8, "wetland", "습지", "#4f8a6e", [160, 170, 180], "침수 산림·관목·초지(160-180)가 가장 큰 무리."),
    (9, "urban", "도시", "#8a8378", [190], f"인공 지표(190)가 육각형 땅의 {round(URBAN_MIN_SHARE * 100)}% 이상이면, 나머지가 무엇이든 도시."),
    (10, "barren", "나지", "#bfae95", [200, 201, 202], "맨땅(200-202: 바위, 모래, 고비 사막)이 가장 큰 무리."),
    (11, "ice", "빙설", "#e8eef2", [220], "만년설·빙하(220)가 가장 큰 무리."),
    (12, "tundra", "툰드라", "#a3a68c", [140], "지의류·이끼(140)가 가장 큰 무리: 북극해 연안의 툰드라." if ID == "neasia" else "지의류·이끼(140)가 가장 큰 무리: 툰드라와 고산 황무지."),
]
COVER_NOTE = (
    "ESA CCI / C3S 2020 토지피복(300 m)을 약 2.4 km 간격으로 표본 추출해 육각형마다 약 400점을 센다. 물(210)과 자료 없음은 "
    "빼고 나머지 육지 점의 비율로 정한다. 외국 땅도 같은 방식으로 칠하고 안개를 씌운다."
)
PCT = {
    "forest": (G_BL_EVER, G_BL_DEC, G_NL_EVER, G_NL_DEC, G_MIXED, G_MOS_TREE), "crop": (G_CROP, G_IRR), "pasture": (G_MOSAIC_CROP,),
    "grass": (G_GRASS, G_MOS_HERB), "shrub": (G_SHRUB, G_SPARSE), "wetland": (G_WET,), "developed": (G_URBAN,),
}
EXTRA_PCT = {"irrigated": (G_IRR,), "tundra": (G_LICHEN,), "barren": (G_BARE,), "ice": (G_ICE,), "urban": (G_URBAN,)}
DOMINANT = [  # (cover id, groups); dict order breaks ties
    ("forest", (G_BL_EVER, G_BL_DEC, G_NL_EVER, G_NL_DEC, G_MIXED, G_MOS_TREE)), (7, (G_CROP, G_IRR)), (6, (G_MOSAIC_CROP,)),
    (5, (G_GRASS, G_MOS_HERB)), (4, (G_SHRUB, G_SPARSE)), (8, (G_WET,)), (10, (G_BARE,)), (11, (G_ICE,)), (12, (G_LICHEN,)),
]


def _lat(v: float) -> str:
    return f"{abs(v):g}°{'N' if v >= 0 else 'S'}"


def classify_relief(mean: float, std: float) -> int:
    if mean >= 2700:
        return PEAKS
    if std >= 260 or mean >= 2300:
        return MOUNTAINS
    if std >= 85:
        return HILLS
    return FLAT


def is_valley_floor(samples) -> bool:
    if len(samples) < 6:
        return False
    v = np.sort(samples)
    lo = v[: max(3, int(len(v) * 0.6))]
    return lo[-1] < 400 and lo[-1] - lo[0] < 60


def dominant_cover(g) -> int:
    land = g.sum() - g[G_WATER] - g[G_NONE]
    if land <= 0:
        return 0
    if g[G_URBAN] / land >= URBAN_MIN_SHARE:
        return 9
    best, best_n = 0, 0
    for cid, groups in DOMINANT:
        n = sum(g[k] for k in groups)
        if n > best_n:
            best, best_n = cid, n
    if best == "forest":
        decid = g[G_BL_DEC] + g[G_BL_EVER]
        conif = g[G_NL_EVER] + g[G_NL_DEC]
        mixed = g[G_MIXED] + g[G_MOS_TREE]
        return max(((1, decid), (2, conif), (3, mixed)), key=lambda t: t[1])[0]
    return best


def simplify(points, min_km: float):
    out = [points[0]]
    for p in points[1:-1]:
        if math.dist(p, out[-1]) >= min_km:
            out.append(p)
    out.append(points[-1])
    return out


def clip_segment(p, q, w, h):
    (x0, y0), (x1, y1) = p, q
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for pk, qk in ((-dx, x0), (dx, w - x0), (-dy, y0), (dy, h - y0)):
        if pk == 0:
            if qk < 0:
                return None
            continue
        t = qk / pk
        if pk < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return None
    return (x0 + t0 * dx, y0 + t0 * dy), (x0 + t1 * dx, y0 + t1 * dy)


def clip_polyline(pts, w, h):
    pieces, cur = [], []
    for p, q in zip(pts, pts[1:]):
        seg = clip_segment(p, q, w, h)
        if seg is None:
            if len(cur) >= 2:
                pieces.append(cur)
            cur = []
            continue
        a, b = seg
        if cur and math.dist(cur[-1], a) < 1e-9:
            cur.append(b)
        else:
            if len(cur) >= 2:
                pieces.append(cur)
            cur = [a, b]
        if b != q:
            pieces.append(cur)
            cur = []
    if len(cur) >= 2:
        pieces.append(cur)
    return pieces


def join_lines(lines, tol: float = 0.5):
    lines = [list(l) for l in lines]
    ends = True
    while ends:
        ends = False
        for a in range(len(lines)):
            if not lines[a]:
                continue
            for b in range(len(lines)):
                if a == b or not lines[b]:
                    continue
                la, lb = lines[a], lines[b]
                for la2, lb2 in ((la, lb), (la, lb[::-1]), (la[::-1], lb), (la[::-1], lb[::-1])):
                    if math.dist(la2[-1], lb2[0]) <= tol:
                        lines[a] = la2 + lb2[1:]
                        lines[b] = []
                        ends = True
                        break
        lines = [l for l in lines if l]
    return lines


def majority(values, centre):
    counts = Counter(values)
    top = max(counts.values())
    tied = [v for v in counts if counts[v] == top]
    return centre if centre in tied else tied[0]


def ring_area(ring):
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]))) / 2


def build() -> None:
    from affine import Affine
    from rasterio.features import rasterize

    ne = load_interim("natural_earth")
    etopo = load_interim("etopo")
    lc = load_interim("esa_cci_lc")
    provinces = load_provinces(ne)
    print(f"    {len(provinces)} provinces: " + ", ".join(f"{c['iso3']} {sum(p['iso3'] == c['iso3'] for p in provinces)}" for c in COUNTRIES))

    # Projection: fit the region's countries with a margin.
    probe = MapProjection(0, 0, 0)
    xs, ys = [], []
    for p in provinces:
        for ring in p["rings"]:
            for lon, lat in ring:
                x, y = probe._albers(lon, lat)
                xs.append(x)
                ys.append(y)
    proj = MapProjection(min(xs), max(ys), MARGIN_KM)
    width = max(xs) - min(xs) + 2 * MARGIN_KM
    height = max(ys) - min(ys) + 2 * MARGIN_KM
    grid = HexGrid.covering(width, height, HEX_RADIUS_KM)
    print(f"    map {width:.0f} × {height:.0f} km; grid {grid.cols}×{grid.rows} = {grid.size} hexes of {HEX_RADIUS_KM:g} km")

    # --- rasterise outlines (2 km) ----------------------------------------------------------------
    W, H = math.ceil(width / RASTER_KM), math.ceil(height / RASTER_KM)
    tr = Affine(RASTER_KM, 0, 0, 0, RASTER_KM, 0)

    def proj_ring(ring):
        return [proj(lon, lat) for lon, lat in ring]

    def in_map(ring):
        return any(-500 <= x <= width + 500 and -500 <= y <= height + 500 for x, y in ring[:: max(1, len(ring) // 40)])

    def poly_geom(pl):
        rings = [proj_ring(r) for r in pl]
        return ring_area(rings[0]), {"type": "Polygon", "coordinates": rings}

    shapes = []
    for k, p in enumerate(provinces):
        for pl in p["polys"]:
            a, g = poly_geom(pl)
            shapes.append((a, g, k + 1))
    shapes.sort(key=lambda s: -s[0])  # big first, so enclaves (Beijing in Hebei's hole) overwrite
    prov_r = rasterize([(g, v) for _, g, v in shapes], out_shape=(H, W), transform=tr, fill=0, dtype="int32")
    cshapes = []
    for c in ne["countries"]:
        ours = c["iso3"] in ISO3
        for pl in c["polys"]:
            if in_map(proj_ring(pl[0])):
                a, g = poly_geom(pl)
                cshapes.append((a, g, 2 if ours else 1))
    cshapes.sort(key=lambda s: -s[0])
    land_r = rasterize([(g, v) for _, g, v in cshapes], out_shape=(H, W), transform=tr, fill=0, dtype="uint8")
    lshapes = [poly_geom(pl)[1] for l in ne["lakes"] for pl in l["polys"]]
    lake_r = rasterize([(g, 1) for g in lshapes], out_shape=(H, W), transform=tr, fill=0, dtype="uint8")
    # Crimea & Sevastopol on the Northeast Asia map: Natural Earth's admin-0 draws them in Ukraine; their admin-1 lists
    # them under Russia. They are dropped from provinces above, so make sure the land raster calls them foreign.
    for p in ne["provinces"]:
        if (p["iso3"], p["name"]) in FOREIGN_PROVINCES:
            g = [(poly_geom(pl)[1], 1) for pl in p["polys"]]
            land_r = np.where(rasterize(g, out_shape=(H, W), transform=tr, fill=0, dtype="uint8") > 0, 1, land_r).astype(np.uint8)

    def sample(r, x, y):
        c, rr = int(x / RASTER_KM), int(y / RASTER_KM)
        if 0 <= c < W and 0 <= rr < H:
            return int(r[rr, c])
        return 0

    def nearest_province(x, y, reach=3):
        c0, r0 = int(x / RASTER_KM), int(y / RASTER_KM)
        best = None
        for d in range(1, reach + 1):
            for dc in range(-d, d + 1):
                for dr in (-d, d) if abs(dc) != d else range(-d, d + 1):
                    c, r = c0 + dc, r0 + dr
                    if 0 <= c < W and 0 <= r < H and prov_r[r, c] > 0:
                        best = int(prov_r[r, c]) - 1
                        return best
        return best

    # --- elevation statistics per hex ---------------------------------------------------------------
    elat, elon, ealt = (np.asarray(etopo[k], dtype=np.float64) for k in ("lat", "lon", "alt"))
    ex, ey = npgeo.project(proj, elon, elat)
    ecell = npgeo.cell_at(grid, ex, ey)
    ok = ecell >= 0
    ecell, ealt = ecell[ok], ealt[ok]
    n_all = np.bincount(ecell, minlength=grid.size)
    s_all = np.bincount(ecell, weights=ealt, minlength=grid.size)
    landm = ealt >= LAND_MIN_ALT_M
    n_land = np.bincount(ecell[landm], minlength=grid.size)
    s_land = np.bincount(ecell[landm], weights=ealt[landm], minlength=grid.size)
    ss_land = np.bincount(ecell[landm], weights=ealt[landm] ** 2, minlength=grid.size)
    ss_all = np.bincount(ecell, weights=ealt ** 2, minlength=grid.size)
    below = ealt < 0
    below_sea = np.bincount(ecell[below], minlength=grid.size)
    below_sum = np.bincount(ecell[below], weights=ealt[below], minlength=grid.size)
    order = np.argsort(ecell[landm], kind="stable")
    land_cells, land_alts = ecell[landm][order], ealt[landm][order]
    starts = np.searchsorted(land_cells, np.arange(grid.size))
    ends = np.searchsorted(land_cells, np.arange(grid.size), side="right")

    def land_samples(i):
        return land_alts[starts[i]:ends[i]]

    def mean_all(i):
        return s_all[i] / n_all[i] if n_all[i] else None

    def sea_share(i):
        return below_sea[i] / n_all[i] if n_all[i] else 0.0

    # --- ownership: majority of 7 sample points -----------------------------------------------------
    R = HEX_RADIUS_KM
    offsets = [(0.0, 0.0)] + [(0.6 * R * math.cos(math.radians(60 * k - 30)), 0.6 * R * math.sin(math.radians(60 * k - 30))) for k in range(6)]
    owner = [WATER] * grid.size
    water = [OCEAN] * grid.size
    gap_points = 0
    for i in range(grid.size):
        cx, cy = grid.center(*grid.col_row(i))
        kinds = []
        for dx, dy in offsets:
            x, y = cx + dx, cy + dy
            if sample(lake_r, x, y):
                kinds.append("lake")
                continue
            pv = sample(prov_r, x, y)
            if pv:
                kinds.append(pv - 1)
                continue
            lv = sample(land_r, x, y)
            if lv == 2:  # inside one of our countries but between province outlines
                k = nearest_province(x, y)
                gap_points += 1
                kinds.append(k if k is not None else FOREIGN)
            elif lv == 1:
                kinds.append(FOREIGN)
            else:
                kinds.append("sea")
        land = [k for k in kinds if not isinstance(k, str)]
        m_all = mean_all(i)
        tidal = kinds[0] == "sea" and m_all is not None and (m_all <= 0 or sea_share(i) >= TIDAL_SEA_SHARE)
        if len(land) * 2 > len(kinds) and not tidal:
            ours = [k for k in land if k >= 0]
            n_foreign = len(land) - len(ours)
            if len(ours) > n_foreign or (ours and len(ours) == n_foreign and kinds[0] != FOREIGN):
                owner[i] = majority(ours, kinds[0])
            else:
                owner[i] = FOREIGN
            water[i] = LAND
        else:
            wet = [k for k in kinds if isinstance(k, str)]
            above_sea = m_all is not None and m_all > 0
            lakeish = "lake" in wet and (above_sea or majority(wet, kinds[0] if kinds[0] in wet else "lake") == "lake")
            water[i] = LAKE if lakeish else OCEAN

    slivers = []
    for i in range(grid.size):
        if water[i] != OCEAN:
            continue
        m = mean_all(i)
        land_nb = [owner[j] for j in grid.neighbours(i) if water[j] == LAND]
        border = FOREIGN in land_nb and any(o >= 0 for o in land_nb)
        if m is not None and m > 0 and sea_share(i) < TIDAL_SEA_SHARE and (len(land_nb) >= 4 or border):
            slivers.append((i, Counter(land_nb).most_common(1)[0][0]))
    for i, o in slivers:
        owner[i], water[i] = o, LAND
    print(f"    {gap_points} sample points fell between province outlines; {len(slivers)} sliver water hexes turned into land")

    # Every province should own at least one hex. A province smaller than a hex (Seoul, Hong Kong, Macau) or an island
    # province that loses the majority vote to the sea (Jeju, Okinawa) gets the hex holding most of its raster pixels:
    # a sea hex becomes land, a neighbour's hex changes hands if that neighbour keeps more than three.
    counts = Counter(o for o in owner if o >= 0)
    for k, p in enumerate(provinces):
        if counts[k]:
            continue
        rr, cc = np.nonzero(prov_r == k + 1)
        if not len(rr):
            print(f"    ! {p['ko']}: no raster pixels")
            continue
        cells = npgeo.cell_at(grid, (cc + 0.5) * RASTER_KM, (rr + 0.5) * RASTER_KM)
        cells = cells[cells >= 0]
        hits = np.bincount(cells, minlength=grid.size)
        ranked = [j for j in np.argsort(-hits)[:6] if hits[j] > 0]  # only hexes the province actually touches
        done = False
        for j in (int(j) for j in ranked):
            if water[j] != LAND:
                owner[j], water[j] = k, LAND
                done = True
            elif owner[j] >= 0 and counts[owner[j]] > 3:
                counts[owner[j]] -= 1
                owner[j] = k
                done = True
            if done:
                counts[k] += 1
                print(f"    {p['ko']} had no hex: given hex {j}")
                break
        if not done:
            # Crowded corners (the Nile delta, Caracas, London inside its neighbours on the 50 km world map): look one
            # ring further and take a hex from a neighbour that keeps at least one, the biggest neighbour first.
            near = [int(j) for j in ranked if j >= 0]
            near += [n for j in list(near) for n in grid.neighbours(j) if n not in near]
            options = [j for j in near if water[j] == LAND and owner[j] >= 0 and owner[j] != k and counts[owner[j]] > 1
                       and provinces[owner[j]]["iso3"] == p["iso3"]]
            sea = [j for j in near if water[j] != LAND]
            if options:
                j = max(options[:12], key=lambda j: counts[owner[j]])
                counts[owner[j]] -= 1
                owner[j] = k
                counts[k] += 1
                done = True
                print(f"    {p['ko']} had no hex: given hex {j} from a neighbour")
            elif sea:  # ... or the nearest sea hex off its coast
                j = sea[0]
                owner[j], water[j] = k, LAND
                counts[k] += 1
                done = True
                print(f"    {p['ko']} had no hex: given sea hex {j} off its coast")
        if not done:
            print(f"    ! {p['ko']} has no hex")

    # --- elevation, depth classes, relief -----------------------------------------------------------
    elev = [0] * grid.size
    relief = [FLAT] * grid.size
    elev_max = [0] * grid.size
    valley = 0
    for i in range(grid.size):
        if water[i] == LAND:
            if n_land[i]:
                m = s_land[i] / n_land[i]
                sd = math.sqrt(max(0.0, ss_land[i] / n_land[i] - m * m))
            elif n_all[i]:
                m = max(s_all[i] / n_all[i], 0.0)
                sd = math.sqrt(max(0.0, ss_all[i] / n_all[i] - (s_all[i] / n_all[i]) ** 2))
            else:
                continue
            elev[i] = round(m)
            relief[i] = classify_relief(max(m, 0.0), sd)
            smp = land_samples(i)
            if relief[i] in (HILLS, MOUNTAINS) and is_valley_floor(smp):
                relief[i] -= 1
                valley += 1
            if len(smp):
                elev_max[i] = max(0, int(round(float(smp.max()))))
        else:
            m = mean_all(i)
            if m is None:
                elev[i] = -4000
            elif water[i] != LAKE and below_sea[i]:
                elev[i] = round(below_sum[i] / below_sea[i])
            else:
                elev[i] = min(round(m), 0)
            if water[i] == OCEAN:
                near_land = any(water[j] == LAND for j in grid.neighbours(i))
                water[i] = COAST if near_land or elev[i] > COAST_DEPTH_M else OCEAN
    print(f"    {valley} valley-floor hexes eased one relief class")

    # --- land cover from ESA CCI ----------------------------------------------------------------------
    gcount = np.zeros((grid.size, NG), dtype=np.int64)
    for path in lc["tiles"]:
        z = np.load(path)
        a = z["lccs"]
        west, north, px = float(z["west"]), float(z["north"]), float(z["px"])
        for r0 in range(0, a.shape[0], 400):
            block = a[r0:r0 + 400]
            lon, lat = npgeo.lonlat_grid(west, north - r0 * px, px, block.shape)
            x, y = npgeo.project(proj, lon.ravel(), lat.ravel())
            cell = npgeo.cell_at(grid, x, y)
            g = LUT[block.ravel()]
            okc = cell >= 0
            gcount += np.bincount(cell[okc] * NG + g[okc], minlength=grid.size * NG).reshape(grid.size, NG)
    cover = [0] * grid.size
    pct = {k: [0] * grid.size for k in PCT}
    extra = {k: [0] * grid.size for k in EXTRA_PCT}
    for i in range(grid.size):
        if water[i] != LAND:
            continue
        g = gcount[i]
        landn = g.sum() - g[G_WATER] - g[G_NONE]
        cover[i] = dominant_cover(g)
        if landn <= 0:
            continue
        for k, groups in PCT.items():
            pct[k][i] = int(round(100 * sum(g[j] for j in groups) / landn))
        for k, groups in EXTRA_PCT.items():
            extra[k][i] = int(round(100 * sum(g[j] for j in groups) / landn))
    tot = gcount.sum(axis=1)
    land_frac = [round(float(1 - gcount[i, G_WATER] / tot[i]), 3) if tot[i] else (1.0 if water[i] == LAND else 0.0) for i in range(grid.size)]
    no_cover = sum(1 for i in range(grid.size) if water[i] == LAND and cover[i] == 0)
    print(f"    land cover: {no_cover} land hexes without samples; " +
          ", ".join(f"{name} {sum(1 for c in cover if c == cid)}" for cid, _, name, *_ in COVER))

    # --- rivers ---------------------------------------------------------------------------------------
    by_river: dict[tuple, list] = {}
    for r in ne["rivers"]:
        if r["rank"] > 8 or (r.get("featurecla") or "").startswith("Lake Centerline"):
            continue
        line = [proj(lon, lat) for lon, lat in r["line"]]
        name = r.get("name_ko") or r.get("name") or r.get("name_en") or ""
        by_river.setdefault((name, r["rank"]), []).extend(clip_polyline(line, width, height))
    rivers = []
    for (name, rank), parts in by_river.items():
        for piece in join_lines(parts):
            if sum(math.dist(a, b) for a, b in zip(piece, piece[1:])) < 20.0:
                continue
            pts = simplify(piece, 5.0)
            if len(pts) >= 2:
                rivers.append({"name": name or None, "rank": rank, "pts": [round(v, 1) for p in pts for v in p]})
    print(f"    {len(rivers)} river lines")

    cover_table = [{"id": 0, "key": "none", "name": "없음", "rule": "물, 또는 토지피복 표본이 없는 땅."}] + [
        {"id": cid, "key": key, "name": name, "color": color, "lccs": codes, "rule": rule} for cid, key, name, color, codes, rule in COVER
    ]
    tables = {"water": WATER_TABLE, "relief": RELIEF_TABLE, "cover": cover_table,
              "notes": {"water": WATER_NOTE, "relief": RELIEF_NOTE, "cover": COVER_NOTE}}
    states_out = [{"fips": p["id"], "abbr": p["short"], "name": p["ko"], "name_en": p["name_en"], "country": p["iso3"],
                   "type": p.get("type_en")} for p in provinces]
    countries_out = [{**c, "states": [k for k, p in enumerate(provinces) if p["iso3"] == c["iso3"]]} for c in COUNTRIES]
    world = {
        "version": 2, "grid": grid.to_dict(), "width": round(width, 1), "height": round(height, 1), "margin": MARGIN_KM,
        "owner": owner, "county": list(owner), "elev": elev, "elev_max": elev_max, "water": water, "relief": relief,
        "cover": cover, "pct": pct, "tables": tables, "states": states_out, "counties": states_out and [
            {"geoid": p["id"], "name": p["ko"]} for p in provinces],
        "countries": countries_out, "rivers": rivers,
        "region": {"id": ID, "name": NAME, "en": EN, "short": SHORT, "group": GROUP, "hex_km": HEX_RADIUS_KM,
                   "projection": (f"Equal Earth, {EQUAL_EARTH['lon0']:g}°E" if EQUAL_EARTH else
                                  f"Albers equal-area conic, {ALBERS['lon0']:g}°E, parallels {_lat(ALBERS['lat1'])}/{_lat(ALBERS['lat2'])}"),
                   "projection_ko": PROJECTION_KO, "proj": proj.web_dict(), "notes": PEDIA, "foreign": FOREIGN_NOTE},
    }
    write_web("world.json", world)
    from ..core.paths import INTERIM
    np.savez_compressed(INTERIM / "_world_raster.npz", prov=prov_r.astype(np.int16), land=land_r.astype(np.uint8), km=RASTER_KM)
    save_interim("_world", {
        "grid": grid.to_dict(), "projection": proj.to_dict(), "owner": owner, "water": water, "cover": cover, "pct": pct,
        "extra_pct": extra, "land_frac": land_frac, "elev": elev, "relief": relief, "elev_max": elev_max,
        "states": [p["id"] for p in provinces], "provinces": [{k: p.get(k) for k in ("id", "code", "iso3", "name", "name_en", "ko", "short", "type_en", "label", "wikidata")} for p in provinces],
    })
