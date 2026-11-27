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
        ids = re.findall(r'\{ id: "([a-z]+)"', js)
        self.assertEqual([i for i in ids if i != "us"], ALL)
        self.assertIn("us", ids)


if __name__ == "__main__":
    unittest.main()
