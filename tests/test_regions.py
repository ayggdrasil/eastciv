"""Region profiles (pipeline/core/regions/*.py): every map's settings are complete and consistent."""

import importlib
import re
import unittest

from pipeline.core.regions import ALL

REQUIRED = ["ID", "NAME", "EN", "SHORT", "GROUP", "GROUP_EN", "COUNTRIES", "ALBERS", "PROJECTION_KO", "WRAP_WEST_OF", "LON", "LAT",
            "HEX_KM", "MARGIN_KM"]


class RegionProfiles(unittest.TestCase):
    def test_profiles(self):
        for rid in ALL:
            with self.subTest(region=rid):
                p = importlib.import_module(f"pipeline.core.regions.{rid}")
                for k in REQUIRED:
                    self.assertTrue(hasattr(p, k), f"{rid}: {k} missing")
                self.assertEqual(p.ID, rid)
                iso = [c["iso3"] for c in p.COUNTRIES]
                self.assertEqual(len(iso), len(set(iso)), f"{rid}: duplicate countries")
                for c in p.COUNTRIES:
                    self.assertTrue(re.fullmatch(r"[A-Z]{3}", c["iso3"]))
                    self.assertTrue(re.fullmatch(r"#[0-9a-f]{6}", c["color"]), c)
                    for k in ("name", "short", "en", "capital", "emblem"):
                        self.assertTrue(c.get(k), f"{rid} {c['iso3']}: {k}")
                self.assertLess(p.LON[0], p.LON[1])
                self.assertLess(p.LAT[0], p.LAT[1])
                self.assertTrue(10 <= p.HEX_KM <= 50)
                for (iso3, _), (ko, en) in getattr(p, "GROUP_KO", {}).items():
                    self.assertIn(iso3, iso)
                    self.assertTrue(ko and en)
                for iso3, mode in getattr(p, "GROUPING", {}).items():
                    self.assertIn(iso3, iso)
                    self.assertIn(mode, ("region", "country"))
                self.assertTrue(set(getattr(p, "TRADE_ZONES", iso)) - set(getattr(p, "EXTRA_ECONOMIES", [])) <= set(iso))

    def test_web_list_matches(self):
        """web/js/region.js lists every pipeline region (plus the US original)."""
        from pathlib import Path
        js = (Path(__file__).resolve().parents[1] / "web" / "js" / "region.js").read_text()
        ids = re.findall(r'^\s*R\("([a-z]+)"', js, re.M)
        self.assertEqual([i for i in ids if i != "us"], ALL)
        self.assertIn("us", ids)


if __name__ == "__main__":
    unittest.main()


class EqualEarthTest(unittest.TestCase):
    """The world map's projection: inverse undoes forward, and areas are true (equal-area)."""

    def test_roundtrip_and_area(self):
        import math
        from pipeline.core.geo import R_EARTH_KM, EqualEarth
        e = EqualEarth(11.0)
        for lon, lat in [(11, 0), (127, 37.5), (-70, -55), (190, 66), (-160, 20), (0, 84)]:
            x, y = e(lon, lat)
            lo, la = e.inverse(x, y)
            self.assertAlmostEqual((lo - lon + 180) % 360 - 180, 0, places=6)  # longitudes may come back wrapped
            self.assertAlmostEqual(la, lat, places=6)
        for lat in (0, 30, 60, 80):
            corners = [e(20, lat), e(21, lat), e(21, lat + 1), e(20, lat + 1)]
            area = abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]))) / 2
            true = R_EARTH_KM ** 2 * math.radians(1) * (math.sin(math.radians(lat + 1)) - math.sin(math.radians(lat)))
            self.assertAlmostEqual(area / true, 1.0, places=3)
