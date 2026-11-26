"""Validate web/data/*.json for the eastciv build and print a short data-quality report.

Every line is PASS, NOTE, WARN or FAIL; any FAIL exits 1. Builders may add their own lines with check(web_dir)
(see pipeline/build/__init__.py); they are discovered and run after the core checks.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from .core.paths import WEB_DATA

CORE = ["world.json", "cities.json", "nation.json", "states.json", "lenses.json", "resources.json", "sources.json"]
OPTIONAL = ["infrastructure.json", "military.json", "wonders.json", "trade.json", "citizens.json", "districts.json",
            "disasters.json", "counties.json"]
EAGER_MAX = 300_000


class Report:
    def __init__(self):
        self.lines = []

    def add(self, level, msg):
        self.lines.append((level, msg))

    def __getattr__(self, level):
        if level in ("PASS", "NOTE", "WARN", "FAIL"):
            return lambda msg: self.add(level, msg)
        raise AttributeError(level)


def load(name, web_dir):
    p = Path(web_dir) / name
    return json.loads(p.read_text()) if p.exists() else None


def run(web_dir: Path = WEB_DATA) -> Report:
    r = Report()
    docs = {}
    for name in CORE:
        d = load(name, web_dir)
        if d is None:
            r.FAIL(f"{name} missing")
        docs[name] = d
    w = docs.get("world.json")
    if w:
        n = w["grid"]["cols"] * w["grid"]["rows"]
        bad = [k for k in ("owner", "county", "elev", "water", "relief", "cover") if len(w.get(k) or []) != n]
        (r.FAIL if bad else r.PASS)(f"world.json: {w['grid']['cols']}×{w['grid']['rows']} = {n} hexes" + (f"; wrong length: {bad}" if bad else ""))
        owned = Counter(o for o in w["owner"] if o >= 0)
        empty = [s["name"] for k, s in enumerate(w["states"]) if not owned[k]]
        (r.WARN if empty else r.PASS)(f"world.json: {len(w['states'])} provinces, {sum(owned.values())} province hexes" + (f"; without hexes: {empty}" if empty else ""))
        for lens in (docs.get("lenses.json") or {}).get("lenses", []):
            if len(lens["values"]) != n:
                r.FAIL(f"lens {lens['id']}: {len(lens['values'])} values for {n} hexes")
        cities = docs.get("cities.json") or []
        bad_cells = [c["name"] for c in cities if not (0 <= c["cell"] < n and w["owner"][c["cell"]] >= 0)]
        (r.FAIL if bad_cells else r.PASS)(f"cities.json: {len(cities)} cities on province hexes" + (f"; bad: {bad_cells[:5]}" if bad_cells else ""))
        ids = [c["id"] for c in cities]
        if len(ids) != len(set(ids)):
            r.FAIL("cities.json: duplicate ids")
        names = Counter(c["name"] for c in cities)
        dup = [k for k, v in names.items() if v > 1]
        (r.WARN if dup else r.PASS)("cities.json: city names unique" if not dup else f"cities.json: duplicate names {dup[:8]}")
        abbr = Counter(s["abbr"] for s in w["states"])
        if any(v > 1 for v in abbr.values()):
            r.FAIL(f"world.json: duplicate province abbr {[k for k, v in abbr.items() if v > 1]}")
    nat = docs.get("nation.json")
    if nat:
        keys = [y["key"] for y in nat["yields"]]
        r.PASS(f"nation.json: yields {keys}; region population {nat['nation']['population'] / 1e9:.3f} bn, GDP PPP ${nat['nation']['gdp'] / 1e12:.1f} T")
        for c in nat.get("countries", []):
            wb = c.get("population_wb")
            if wb:
                gap = c["population"] / wb - 1
                (r.WARN if abs(gap) > 0.05 else r.PASS)(f"{c['short']}: map population {c['population'] / 1e6:.1f} M vs World Bank {wb / 1e6:.1f} M ({gap:+.1%})")
    for name in OPTIONAL:
        p = Path(web_dir) / name
        if not p.exists():
            r.NOTE(f"{name} not built (optional)")
            continue
        size = p.stat().st_size
        if name in ("infrastructure.json", "military.json", "wonders.json", "trade.json") and size > EAGER_MAX:
            r.WARN(f"{name} is {size / 1e3:.0f} kB (eager files should stay under ~300 kB)")
        else:
            r.PASS(f"{name}: {size / 1e3:.0f} kB")
    src = docs.get("sources.json") or []
    cited = {l.get("source") for l in (docs.get("lenses.json") or {}).get("lenses", [])}
    missing = sorted(s for s in cited if s and s not in {x["id"] for x in src})
    (r.WARN if missing else r.PASS)(f"sources.json: {len(src)} sources" + (f"; lenses cite unknown {missing}" if missing else ""))
    # builder checks
    from .build import BUILDERS
    for bname, mod in BUILDERS.items():
        fn = getattr(mod, "check", None)
        if callable(fn):
            try:
                for level, msg in fn(Path(web_dir)):
                    r.add(level, f"{bname}: {msg}")
            except Exception as exc:  # noqa: BLE001
                r.FAIL(f"{bname}: check raised {exc!r}")
    return r


def main(web_dir: Path = WEB_DATA) -> int:
    r = run(web_dir)
    for level, msg in r.lines:
        print(f"  {level:4}  {msg}")
    fails = sum(1 for lv, _ in r.lines if lv == "FAIL")
    print(f"  {len(r.lines)} checks, {fails} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
