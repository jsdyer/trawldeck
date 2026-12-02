import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "web/data"


class SurveyTests(unittest.TestCase):
    def test_manifest_matches_joined_archive(self):
        meta = json.loads((DATA/"status.json").read_text())
        index = json.loads((DATA/"index.json").read_text())
        tows = set()
        catches, codes = 0, set()
        for year in index["years"]:
            for tow in json.loads((DATA / f"{year}.json").read_text()):
                self.assertTrue(tow["day"].startswith(str(year)))
                self.assertNotIn(tow["id"], tows)
                self.assertTrue(-69 <= tow["lon"] <= -56.6 and 41.65 <= tow["lat"] <= 47.7)
                tows.add(tow["id"])
                self.assertEqual(len(tow["catch"]), len({entry[0] for entry in tow["catch"]}))
                for code,mass,pieces in tow["catch"]:
                    self.assertIn(str(code), index["taxa"])
                    codes.add(code)
                catches += len(tow["catch"])
        self.assertEqual((len(tows), catches, len(codes)),(meta["records"],meta["catches"],meta["observed_taxa"]))
        self.assertIn(index["default"],tows)
