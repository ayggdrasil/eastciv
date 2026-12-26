"""Write the small files a map page starts from, out of the region's full data files (run after translate_data.py):

    web/data/<region>/start.json, start.en.json   all the first frame needs, in Korean and in English
    web/data/<region>/lens/<id>.json              one lens's value per hex, loaded when the lens is shown
    web/data/<region>/rivers.json                 the exact river lines, loaded after the first frame

The full files are about 2.6 MB on the wire for the world map and most of it is not on the first screen; the page reads
the rest (cities, nation, states, resources, sources) once the map is up. web/js/start.js undoes the packing.

    uv run python tools/pack_start.py [region ...]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline.core.regions import ALL  # noqa: E402

DATA = ROOT / "web" / "data"
HANGUL = re.compile("[가-힣]")
# What the map, its banners and the search box show of a city before cities.json is in.
CITY_KEYS = ["id", "name", "country", "capital", "cell", "population", "growth"]


def translate(data, table: dict, own: dict | None = None):
    """The same swap as translateData() in web/js/i18n.js."""
    if own and isinstance(data, dict):
        return {k: translate(v, {**table, **own[f"@{k}"]} if f"@{k}" in own else table) for k, v in data.items()}

    def swap(s):
        return table.get(s, s) if HANGUL.search(s) else s

    def walk(x):
        if isinstance(x, str):
            return swap(x)
        if isinstance(x, list):
            return [walk(v) for v in x]
        if isinstance(x, dict):
            return {swap(k): walk(v) for k, v in x.items()}
        return x

    return walk(data)


def simplify(pts: list[float], tol: float) -> list[float]:
    """Douglas-Peucker on a flat x, y list: drop points closer than `tol` to the line without them."""
    p = list(zip(pts[::2], pts[1::2]))
    keep = {0, len(p) - 1}
    todo = [(0, len(p) - 1)]
    while todo:
        a, b = todo.pop()
        (ax, ay), (bx, by) = p[a], p[b]
        dx, dy = bx - ax, by - ay
        length = (dx * dx + dy * dy) ** 0.5
        far, at = tol, None
        for i in range(a + 1, b):
            ex, ey = p[i][0] - ax, p[i][1] - ay
            d = abs(ex * dy - ey * dx) / length if length else (ex * ex + ey * ey) ** 0.5
            if d > far:
                far, at = d, i
        if at is not None:
            keep.add(at)
            todo += [(a, at), (at, b)]
    return [v for i in sorted(keep) for v in p[i]]


def pack_rivers(rivers: list[dict], unit: float, tol: float = 0) -> dict:
    """{unit, rivers: [[rank, x, y, dx, dy, ...]]}: whole multiples of `unit` km, each point as the step from the last."""
    out = []
    for r in rivers:
        pts = [round(v / unit) for v in (simplify(r["pts"], tol) if tol else r["pts"])]
        out.append([r["rank"], *pts[:2], *(b - a for a, b in zip(pts, pts[2:]))])
    return {"unit": unit, "rivers": out}


def steps(values: list[int]) -> list[int]:
    return [b - a for a, b in zip([0, *values], values)]


def pack(region: str) -> None:
    folder = DATA / region
    en = json.loads((folder / "en.json").read_text())
    full = {n: json.loads((folder / f"{n}.json").read_text()) for n in ("world", "cities", "nation", "lenses")}

    def write(name: str, doc) -> int:
        path = folder / f"{name}.json"
        path.parent.mkdir(exist_ok=True)
        # U+FFFD stays an escape, as in en.json (translate_data.py).
        path.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")).replace("\ufffd", "\\ufffd"))
        return path.stat().st_size

    for lens in full["lenses"]["lenses"]:
        write(f"lens/{lens['id']}", lens["values"])
    write("rivers", pack_rivers(full["world"]["rivers"], 0.1))

    for lang in ("ko", "en"):
        doc = full if lang == "ko" else {n: translate(d, en["strings"], en["files"].get(n)) for n, d in full.items()}
        world, nation, lenses = doc["world"], doc["nation"], doc["lenses"]
        size = write("start" if lang == "ko" else "start.en", {
            "version": 1,
            "region": region,
            "world": {
                **{k: v for k, v in world.items() if k not in ("rivers", "county", "counties")},
                "elev": steps(world["elev"]),
                "rivers": pack_rivers(world["rivers"], 1, world["grid"]["radius"] / 10),
            },
            "cities": [{k: c[k] for k in CITY_KEYS if k in c} for c in doc["cities"]],
            "nation": {**nation, "countries": [{k: v for k, v in c.items() if k != "wb"} for c in nation["countries"]]},
            "lenses": {**lenses, "lenses": [{k: v for k, v in x.items() if k != "values"} for x in lenses["lenses"]]},
        })
        print(f"web/data/{region}/start{'' if lang == 'ko' else '.en'}.json: {size / 1e6:.2f} MB")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("regions", nargs="*", default=ALL)
    for r in ap.parse_args().regions:
        pack(r)


if __name__ == "__main__":
    main()
