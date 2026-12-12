"""Optional rebuild of the two Natural Earth 1:50m locator maps."""
import json
from pathlib import Path
import sys
from urllib.request import urlopen
from prepare_coast import SOURCE, clip


def locator(data, west, east, south, north):
    tags = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 352 232">',
            '<desc>Natural Earth public domain land. North is up.</desc>',
            '<rect width="352" height="232" fill="#153d50"/>',
            '<g fill="#57786e" stroke="#819e93" stroke-width=".5" fill-rule="evenodd">']
    for feature in data['features']:
        geometry = feature['geometry']
        coords = geometry['coordinates']
        for polygons in coords if geometry['type'] == 'MultiPolygon' else [coords]:
            lines = []
            for ring in polygons:
                for axis, border, lower in ((0, west, True), (0, east, False), (1, south, True), (1, north, False)):
                    ring = clip(ring, axis, border, lower)
                if len(ring) > 2:
                    points = ' '.join(f'{(x-west)*352/(east-west):.1f},{(north-y)*232/(north-south):.1f}'
                                      for x, y in ring)
                    lines.append('M' + points + 'Z')
            if lines:
                tags.append(f'<path d="{" ".join(lines)}"/>')
    return '\n'.join([*tags, '</g></svg>'])


if __name__ == '__main__':
    land = json.loads(Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else urlopen(SOURCE).read())
    root = Path(__file__).resolve().parents[1] / 'web'
    for key, bounds in {'east': (-71,-46,40,51), 'west': (-138,-117,46,55)}.items():
        (root / f'effort-{key}.svg').write_text(locator(land, *bounds))
