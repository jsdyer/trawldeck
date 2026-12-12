import unittest
import json
from scripts.import_effort import plan, aggregate, DATASET


class EffortTests(unittest.TestCase):
    def test_polygon(self):
        url, data = plan('2012-01', '2024-01', [-65, 42, -59, 45])
        self.assertIn('spatial-aggregation=true', url)
        self.assertIn('group-by=GEARTYPE', url)
        points = json.loads(data)['geojson']['coordinates'][0]
        self.assertEqual(points[0], points[-1])
        self.assertEqual(points[2], [-59, 45])

    def test_whitelist_and_calendar(self):
        rows = [{'date': '2020-03', 'geartype': 'TRAWLERS', 'hours': 12.333, 'extra': 'ignored'},
                {'date': '2020-03', 'geartype': 'Other', 'hours': 5},
                {'date': '2020-04', 'hours': 1}]
        data = aggregate({'entries': [{DATASET: rows}]}, '2020-01', '2020-04')
        self.assertEqual(data, [{'month': '2020-03', 'hours': 17.33, 'gear': {'other': 5, 'trawlers': 12.33}}])

    def test_bad_release(self):
        row = {'date': '2020-04', 'hours': 1}
        for doc in ([row, row], [{**row, 'hours': -1}], [{'date': '2020-02'}],
                    {'entries': [row], 'nextOffset': 1}, [], {}, [{**row, 'hours': float('nan')}]):
            with self.assertRaises(ValueError):
                aggregate(doc, '2020-01', '2021-01')
