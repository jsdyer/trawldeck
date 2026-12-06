import json
from io import BytesIO
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "web/data"
sys.path.insert(0, str(ROOT / "scripts"))
from import_survey import CONFIG, publish


def archive_bytes(day="2023-08-07", date_column="SDATE"):
    output = BytesIO()
    with ZipFile(output, "w") as archive:
        archive.writestr("test_GSSPECIES.csv", "CODE,COMM,SCI_NAME\n1,Cod,Gadus morhua\n")
        archive.writestr("test_GSINF.csv", f"MISSION,SETNO,{date_column},STRAT,SLAT,SLONG,DUR,DIST,DEPTH,SURF_TEMP,BOTT_TEMP,GEARDESC\n"
                         f"TEST,1,{day},480,44,-63,30,1,123,12,6,Research trawl\n")
        archive.writestr("test_GSCAT.csv", "MISSION,SETNO,SPEC,TOTWGT,TOTNO\nTEST,1,1,0.5,1\n")
    return output.getvalue()


class SurveyTests(unittest.TestCase):
    def test_online_recheck_keeps_retrieval_and_observation_dates(self):
        archive = archive_bytes()
        with tempfile.TemporaryDirectory() as temporary, patch.dict(CONFIG, default="TEST-1", logs=[]):
            target = Path(temporary) / "data"
            original = publish(archive, target, "2026-12-02", online=False)
            self.assertNotIn("checked_at", original)
            checked = publish(archive, target, "2026-12-05", online=True)
            self.assertEqual(checked["retrieved"], "2026-12-02")
            self.assertEqual(checked["through"], "2023-08-07")
            self.assertTrue(checked["checked_at"].endswith("Z"))
            self.assertEqual(publish(archive, target, "2026-12-06", online=False), checked)

    def test_schema_and_coverage_failures_leave_receipt_and_records(self):
        with tempfile.TemporaryDirectory() as temporary, patch.dict(CONFIG, default="TEST-1", logs=[]):
            target = Path(temporary) / "data"
            publish(archive_bytes(), target, "2026-12-02", online=True)
            original = {path.name: path.read_bytes() for path in target.iterdir()}
            with self.assertRaisesRegex(ValueError, "changed the GSINF columns"):
                publish(archive_bytes(date_column="Unknown"), target, "2026-12-05", online=True)
            with self.assertRaisesRegex(ValueError, "lost previously published coverage"):
                publish(archive_bytes(day="2024-08-07"), target, "2026-12-05", online=True)
            self.assertEqual({path.name: path.read_bytes() for path in target.iterdir()}, original)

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


class HistoryTests(unittest.TestCase):
    def test_counts_positive_weight_or_pieces_once_and_keeps_missing_separate(self):
        from history import summarize
        data = summarize([
            dict(id="a", catch=[[9999,0,1],[2,None,None]]),
            dict(id="b", catch=[[9999,4,None]]),
            dict(id="c", catch=[[9999,0,None]]),
            dict(id="d", catch=[[9999,3,1]]),
            dict(id="e", catch=[])])
        self.assertEqual(data["total"],5)
        self.assertEqual(data["groups"]["9999"],dict(entries=4,positive=3,largest=4,tow="b"))
        self.assertEqual(data["groups"]["2"],dict(entries=1,positive=0,largest=None,tow=None))
        with self.assertRaises(ValueError):
            summarize([dict(id="a",catch=[[1,1,1],[1,1,1]])])
