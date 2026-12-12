"""Fetch monthly AIS model estimates. Keep only region, month and gear aggregates."""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import io
import json
import math
import os
from pathlib import Path
import re
import time
from urllib import error, parse, request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
REPORT = 'https://gateway.api.globalfishingwatch.org/v3/4wings/report'
DATASET = 'public-global-fishing-effort:latest'
LIMIT = 8 * 1024 * 1024


class NoRedirect(request.HTTPRedirectHandler):
    """Never forward the access token to a different URL."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def plan(start, end, bounds):
    w, s, e, n = bounds
    if not (-180 <= w < e <= 180 and -90 <= s < n <= 90):
        raise ValueError("Invalid region")
    polygon = [[w, s], [e, s], [e, n], [w, n], [w, s]]
    query = parse.urlencode({'format': 'JSON', 'temporal-resolution': 'MONTHLY',
                             'spatial-aggregation': 'true', 'spatial-resolution': 'LOW', 'group-by': 'GEARTYPE',
                             'datasets[0]': DATASET, 'date-range': f'{start}-01,{end}-01'})
    return REPORT + '?' + query, json.dumps({'geojson': {'type': 'Polygon', 'coordinates': [polygon]}}).encode()


def fetch(token, url, body):
    headers = {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json',
               'Accept': 'application/json', 'User-Agent': 'CoolCode-TrawlDeck/1.0 (+https://coolcode.ca/trawldeck/)'}
    for attempt in range(3):
        try:
            with request.build_opener(NoRedirect()).open(request.Request(url, body, headers), timeout=90) as resp:
                raw = resp.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise ValueError('Unexpected report size')
            if raw.startswith(b'PK'):
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    files = [f for f in z.infolist() if f.filename.endswith('.json') and f.file_size <= LIMIT]
                    if len(files) != 1:
                        raise ValueError('Unexpected report archive')
                    raw = z.read(files[0])
            return json.loads(raw)
        except error.HTTPError as exc:
            if exc.code == 422:
                try:
                    messages = json.loads(exc.read(8192)).get("messages", [])
                    for item in messages[:3]:
                        # Only report fixed validation terms. Never log response text.
                        detail = str(item.get("detail", "")).lower()
                        terms = ("date", "range", "year", "month", "day", "group", "dataset", "polygon",
                                 "geojson", "temporal", "spatial", "resolution", "aggregation", "format",
                                 "required", "limit", "valid", "maximum", "minimum", "geartype", "filter")
                        print("Report validation topics", [term for term in terms if term in detail],
                              re.findall(r"\b[0-9]{1,4}(?= days?\b)", detail))
                except (ValueError, AttributeError, TypeError):
                    pass
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise ValueError('Global Fishing Watch HTTP ' + str(exc.code)) from None
        except (OSError, error.URLError):
            if attempt == 2:
                raise ValueError('Global Fishing Watch could not be reached') from None
        time.sleep(8 * (attempt + 1))


def rows(doc):
    if isinstance(doc, dict):
        if doc.get('nextOffset') or doc.get('nextCursor'):
            raise ValueError("Unexpected pagination")
        doc = doc.get('entries')
    if not isinstance(doc, list):
        raise ValueError('Expected a JSON report with entries')
    for item in doc:
        if 'date' in item:
            yield item
        else:
            groups = [v for k, v in item.items() if k.split(':')[0] == DATASET.split(':')[0]]
            if len(groups) != 1 or not isinstance(groups[0], list):
                raise ValueError("Unexpected report dataset")
            yield from groups[0]


def aggregate(doc, start, end):
    totals = defaultdict(dict)
    for item in rows(doc):
        month = str(item.get('date', ''))[:7]
        if not re.fullmatch(r'[0-9]{4}-(0[1-9]|1[0-2])', month):
            raise ValueError('Invalid month')
        if month == end:  # A service may include the first day of the next month.
            continue
        gear = str(item.get('geartype', item.get('gearType')) or 'unknown').lower().replace(' ', '_')
        hours = item.get('hours')
        if not (start <= month < end and re.fullmatch('[a-z_0-9-]{1,48}', gear)
                and type(hours) in (int, float) and math.isfinite(hours) and 0 <= hours < 100_000_000):
            raise ValueError('Invalid month, gear or hours')
        if gear in totals[month]:
            raise ValueError('Repeated gear in an aggregated month')
        totals[month][gear] = hours
    if not totals or not any(sum(g.values()) for g in totals.values()):
        raise ValueError('No hours reported')
    return [{'month': m, 'hours': round(sum(g.values()), 2),
             'gear': {key: round(value, 2) for key, value in sorted(g.items())}}
            for m, g in sorted(totals.items())]


def offset_month(month, offset):
    year, index = divmod(int(month[:4]) * 12 + int(month[5:]) - 1 + offset, 12)
    return f"{year:04d}-{index+1:02d}"


def collect(config, token, today, previous):
    start = config['start']
    end = (today - timedelta(days=5)).strftime('%Y-%m')
    old = {r['id']: r for r in previous.get('regions', [])}
    result = []
    for region in config['regions']:
        key = region['id']
        print('Checking', key, start, 'to', end, '(exclusive)', flush=True)
        # Request complete months. Preserve earlier years and refresh the latest 18 months.
        prior = old.get(key, {})
        if prior and prior['bounds'] != region['bounds']:
            raise ValueError("Use a new area ID when changing geographic bounds")
        resume = prior and previous.get('start') == start and previous.get('dataset') == DATASET
        since = max(start, min(previous['until'], offset_month(end, -18))) if resume else start
        monthly = [m for m in prior.get('months', []) if m['month'] < since]
        while since < end:
            until = min(offset_month(since, 11), end)
            doc = fetch(token, *plan(since, until, region['bounds']))
            monthly.extend(aggregate(doc, since, until))
            since = until
        before = {m['month'] for m in prior.get('months', [])}
        if (before - {m['month'] for m in monthly} or len(monthly) < 12
                or monthly[-1]['month'] < (today - timedelta(days=100)).strftime('%Y-%m')):
            raise ValueError('Incomplete month coverage, retaining prior release')
        result.append({**region, 'months': monthly})
        print('Accepted', len(monthly), 'months', flush=True)
    if set(old) - {x['id'] for x in result} or len(set(x['id'] for x in result)) != len(result):
        raise ValueError('Missing or duplicate region')
    return {'checked': today.isoformat(), 'start': start, 'until': end, 'regions': result,
            'dataset': DATASET, 'credit': 'Powered by Global Fishing Watch.',
            'source': 'https://globalfishingwatch.org/', 'licence': 'https://creativecommons.org/licenses/by-nc/4.0/',
            'method': 'Monthly AIS apparent fishing hours by gear in fixed study rectangles, rounded by CoolCode.'}


def main():
    token = os.getenv('GLOBAL_FISHING_WATCH_TOKEN', '').strip()
    if not token:
        raise SystemExit('Missing Global Fishing Watch repository secret')
    if token.lower().startswith('bearer '):
        token = token[7:].strip()
    if not re.fullmatch(r'[!-~]+', token):
        raise SystemExit('Invalid token format')
    dest = ROOT / 'records/effort.json'
    config = json.loads((ROOT / 'config/effort.json').read_text())
    previous = json.loads(dest.read_text()) if dest.exists() else {}
    result = collect(config, token, datetime.now(timezone.utc).date(), previous)
    dest.parent.mkdir(exist_ok=True)
    stage = dest.with_suffix('.tmp')
    stage.write_text(json.dumps(result, separators=(',', ':')) + '\n')
    stage.replace(dest)


if __name__ == '__main__':
    try:
        main()
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
