"""Crop Natural Earth 1:50m land to the survey chart using only the standard library."""
import argparse
import json
from pathlib import Path
from urllib.request import urlopen

SOURCE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_50m_land.geojson"
WEST, EAST, SOUTH, NORTH = -69.0, -56.6, 41.65, 47.7
WIDTH, HEIGHT = 720, 500


def clip(points, axis, bound, keep_greater):
    clipped = []
    for a, b in zip(points[-1:] + points[:-1], points):
        inside_a = a[axis] >= bound if keep_greater else a[axis] <= bound
        inside_b = b[axis] >= bound if keep_greater else b[axis] <= bound
        if inside_a != inside_b:
            t = (bound - a[axis]) / (b[axis] - a[axis])
            clipped.append([a[i] + t * (b[i] - a[i]) for i in range(2)])
        if inside_b:
            clipped.append(b)
    return clipped


def point(lon, lat):
    return ((lon - WEST) / (EAST - WEST) * WIDTH, (NORTH - lat) / (NORTH - SOUTH) * HEIGHT)


def chart(geo):
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}">',
             '<title>Scotian Shelf and Bay of Fundy region</title>',
             '<desc>Land from Natural Earth, public domain, 1:50m. North is up.</desc>',
             '<rect width="720" height="500" fill="#183e4b"/>']
    for feature in geo["features"]:
        geom = feature["geometry"]
        polygons = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for polygon in polygons:
            paths = []
            for ring in polygon:
                for axis, bound, greater in [(0,WEST,True), (0,EAST,False), (1,SOUTH,True), (1,NORTH,False)]:
                    ring = clip(ring, axis, bound, greater)
                if len(ring) > 2:
                    xy = ' '.join(f'{x:.1f},{y:.1f}' for x,y in (point(*v[:2]) for v in ring))
                    paths.append('M' + xy + 'Z')
            if paths:
                lines.append(f'<path d="{" ".join(paths)}" fill="#57756d" stroke="#8ea89a" stroke-width="0.7" fill-rule="evenodd"/>')
    lines.append('<g stroke="#b1ddd8" opacity=".22" stroke-dasharray="2 5" stroke-width=".8">')
    for lon in range(-68,-56,2):
        x,_ = point(lon,0)
        lines.append(f'<path d="M{x:.1f},0v500"/>')
    for lat in range(42,48):
        _,y = point(0,lat)
        lines.append(f'<path d="M0,{y:.1f}h720"/>')
    lines.append('</g><g fill="#f1f3dc" font-family="system-ui,sans-serif" font-size="15" text-anchor="middle">')
    for label, lon, lat, tilt in [('NOVA SCOTIA',-63.85,45.18,-18),('NEW BRUNSWICK',-66.45,46.48,0),
                                  ('Bay of Fundy',-65.85,45.13,-28),('Scotian Shelf',-61.6,42.75,-16),
                                  ('Cape Breton',-60.8,46.25,-18)]:
        x,y = point(lon,lat)
        lines.append(f'<text x="{x:.1f}" y="{y:.1f}" transform="rotate({tilt} {x:.1f} {y:.1f})">{label}</text>')
    lines.append('</g></svg>')
    return '\n'.join(lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--geojson',type=Path)
    args = parser.parse_args()
    geo = json.loads(args.geojson.read_bytes() if args.geojson else urlopen(SOURCE,timeout=60).read())
    path = Path(__file__).resolve().parents[1] / 'web/coast.svg'
    path.write_text(chart(geo))
