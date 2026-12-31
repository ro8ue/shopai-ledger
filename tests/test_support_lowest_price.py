import html
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from calc import MODELS, m


class SupportLowestPriceTests(unittest.TestCase):
    def test_opening_summaries_name_lowest_paid_app(self):
        data = json.loads((ROOT / "data/apps.json").read_text())
        site = data["site"]
        size = site["sizes"][1]
        paid = {}
        for a in data["apps"]:
            total = MODELS[a["model"]](
                a["params"], size["conv"], size["seats"],
                int(size["conv"] * site["ai_rate"])
            )["total"]
            if a["model"] != "free" and total is not None:
                paid[a["slug"]] = total
        self.assertTrue(paid)
        lowest = min(paid.values())
        for a in data["apps"]:
            with self.subTest(app=a["slug"]):
                page = html.unescape((ROOT / "site" / (a["slug"] + "-pricing.html")).read_text())
                match = re.search(
                    r"For a medium store, the lowest priced paid support app we track is "
                    r"<a href='/?([^']+?)-pricing(?:\.html)?'[^>]*>.*?</a> at (.*?)[.] Run your own volume",
                    page,
                )
                self.assertIsNotNone(match)
                slug, price = match.groups()
                self.assertIn(slug, paid)
                self.assertEqual(paid[slug], lowest)
                self.assertIn(m(lowest), price)
