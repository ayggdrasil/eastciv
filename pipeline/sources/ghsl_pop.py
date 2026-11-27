"""GHSL population grid (GHS-POP R2023A), epochs 2025 and 2015, 30 arc-seconds, summed to 2.5 arc-minute cells."""

import numpy as np

from ..core.source import Source, SourceInfo
from ..core.paths import INTERIM
from ._raster import read_region

EPOCHS = [2025, 2015]
FACTOR = 5  # 30″ → 2.5′ (~4.6 km)


def _name(y):
    return f"GHS_POP_E{y}_GLOBE_R2023A_4326_30ss_V1_0"


def _url(y):
    return (f"https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_POP_GLOBE_R2023A/GHS_POP_E{y}_GLOBE_R2023A_4326_30ss/"
            f"V1-0/{_name(y)}.zip")


class GhslPopulation(Source):
    info = SourceInfo(
        id="ghsl_pop",
        title="GHS-POP R2023A population grid (2025 and 2015)",
        publisher="European Commission, Joint Research Centre (Global Human Settlement Layer)",
        homepage="https://human-settlement.emergentmap.eu/download.php?ds=pop",
        license="CC BY 4.0",
        description="Residential population per 30 arc-second (~1 km) cell for the 2025 epoch (a projection from census data "
        "and built-up area) and the 2015 epoch, summed to 2.5 arc-minute cells and then to hexes.",
        used_for=["Population lens and density", "Population growth lens (2015→2025)", "Hex populations for provinces and countries"],
    )

    def fetch(self, force=False):
        for y in EPOCHS:
            self.download(_url(y), f"{_name(y)}.zip", force=force, expect_binary=True)

    def process(self):
        import rasterio
        out = {}
        for y in EPOCHS:
            with rasterio.open(f"/vsizip/{self.raw_dir / (_name(y) + '.zip')}/{_name(y)}.tif") as ds:
                a, west, north, px = read_region(ds, 1, FACTOR, "sum")
            out[f"pop{y}"] = a.astype(np.float32)
            print(f"    {y}: {a.shape}, total {a.sum() / 1e9:.3f} bn in the window")
        path = INTERIM / "ghsl_pop.npz"
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, west=west, north=north, px=px, **out)
        return {"vintage": "GHS-POP R2023A, epochs 2025 and 2015", "_files": [f"{_name(y)}.zip" for y in EPOCHS],
                "npz": str(path), "epochs": EPOCHS}
