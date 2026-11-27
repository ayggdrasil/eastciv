"""Suggest country colours for a region so that neighbours differ.

Reads web/data/<region>/world.json (built), finds which countries touch on the hex map, and colours them greedily
(biggest first) from a fixed palette, avoiding the colours of neighbours and, where possible, of neighbours'
neighbours. Prints `iso3: colour` lines to paste into the region profile.

    uv run python tools/assign_colors.py africa
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline.core.hexgrid import HexGrid  # noqa: E402

PALETTE = ["#c8443a", "#3d6fc4", "#d9ad3c", "#3f8f5a", "#8a52b0", "#2fa39a", "#d9823b", "#c94a6a", "#6fa8dc", "#9aa040",
           "#9b6b4a", "#e8dcc0"]


def main(region: str) -> None:
    w = json.loads((ROOT / "web" / "data" / region / "world.json").read_text())
    grid = HexGrid(**w["grid"])
    country_of_state = [s["country"] for s in w["states"]]
    owner = w["owner"]
    size = Counter()
    nb = defaultdict(set)
    for i, o in enumerate(owner):
        if o < 0:
            continue
        a = country_of_state[o]
        size[a] += 1
        for j in grid.neighbours(i):
            if owner[j] >= 0 and country_of_state[owner[j]] != a:
                nb[a].add(country_of_state[owner[j]])
    isos = [c["iso3"] for c in w["countries"]]
    color: dict[str, str] = {}
    use = Counter()
    for a in sorted(isos, key=lambda a: -size[a]):
        near = {color[b] for b in nb[a] if b in color}
        far = {color[c] for b in nb[a] for c in nb[b] if c in color and c != a}
        options = [p for p in PALETTE if p not in near and p not in far] or [p for p in PALETTE if p not in near] or PALETTE
        color[a] = min(options, key=lambda p: (use[p], PALETTE.index(p)))
        use[color[a]] += 1
    for a in isos:
        print(f'{a}: {color[a]}  # neighbours: {" ".join(sorted(nb[a]))}')


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "africa")
