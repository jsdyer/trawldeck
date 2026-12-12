import unittest
import json
from datetime import date
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from scripts.import_effort import collect, offset_month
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

    def test_refresh_keeps_history_and_adds_a_new_area(self):
        periods = []

        def sample(_token, url, _body):
            start, end = parse_qs(urlsplit(url).query)['date-range'][0].split(',')
            current = start[:7]
            periods.append(current)
            rows = []
            while current < end[:7]:
                rows.append({'date': current, 'hours': 1})
                current = offset_month(current, 1)
            self.assertLessEqual(len(rows), 11)
            return rows

        region = {'id':'first', 'name':'First', 'bounds':[-65,42,-59,45]}
        config = {'start':'2023-01','regions':[region]}
        with patch('scripts.import_effort.fetch', sample):
            initial = collect(config, 'test', date(2025, 12, 12), {})
            periods.clear()
            config['regions'].append({**region, 'id':'second', 'bounds':[-69,42,-67,45]})
            updated = collect(config, 'test', date(2026, 3, 12), initial)
            self.assertEqual(periods[0], '2024-09')
            self.assertIn('2023-01', periods)
            self.assertEqual(len(updated['regions'][0]['months']), 38)
            self.assertEqual(updated['regions'][0]['months'], updated['regions'][1]['months'])
            config['regions'][0] = {**region, 'bounds':[-67,42,-63,45]}
            with self.assertRaisesRegex(ValueError, 'bounds'):
                collect(config, 'test', date(2026, 4, 12), updated)
