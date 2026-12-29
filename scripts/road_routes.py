"""Generate directional road legs locally. No external requests."""
import argparse
from datetime import date
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import polyline
import osmium
import valhalla

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from road_markers import START


def distance(a, b):
    return math.hypot((a[0]-b[0])*111200, (a[1]-b[1])*88000)


class PublicRoads(osmium.SimpleHandler):
    """Keep restrictions; drop private, conditional and motor-only ways conservatively."""
    def __init__(self, writer):
        super().__init__()
        self.writer = writer

    def node(self, node):
        self.writer.add_node(node)

    def way(self, way):
        t = way.tags
        if not t.get('highway') or t.get('highway') in {
            'motorway', 'motorway_link', 'construction', 'proposed', 'raceway'
        }:
            return
        if t.get('motorroad') == 'yes' or t.get('access') not in (None, 'yes', 'designated', 'public'):
            return
        if t.get('service') in ('driveway', 'parking_aisle') or any(
            tag.k.endswith(':conditional') for tag in t
        ):
            return
        self.writer.add_way(way)

    def relation(self, relation):
        if relation.tags.get('type', '').startswith('restriction'):
            self.writer.add_relation(relation)


def leg(actor, mode, a, b):
    try:
        trip = actor.route({
            'locations': [dict(lat=p[0], lon=p[1], radius=40, minimum_reachability=1)
                          for p in (a, b)],
            'costing': mode, 'costing_options': {mode: {'shortest': True}},
            'shape_format': 'polyline6', 'units': 'kilometers'
        })['trip']
    except valhalla.ValhallaError as error:
        print(mode, a, b, error, file=sys.stderr)
        return None
    line = polyline.decode(trip["legs"][0]["shape"], precision=6)
    if len(line) < 2 or distance(a, line[0]) > 40 or distance(b, line[-1]) > 40:
        return None
    meters = round(trip['summary']['length'] * 1000)
    return [meters, line] if meters > 0 else None


def generate(pbf, acquired, points):
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        roads = folder / 'public.osm.pbf'
        with osmium.SimpleWriter(str(roads)) as writer:
            PublicRoads(writer).apply_file(str(pbf))
        config = valhalla.get_config(tile_extract='', tile_dir=folder)
        path = folder / 'config.json'
        path.write_text(json.dumps(config))
        subprocess.run(['valhalla_build_tiles', '-c', str(path), '-j', '2', str(roads)],
                       cwd=tmp, check=True)
        actor = valhalla.Actor(config)
        data = {'points': points, 'date': acquired.isoformat(), 'source': 'OSM / ODbL 1.0'}
        for mode in ('pedestrian', 'bicycle'):
            data[mode] = [[leg(actor, mode, a, b) if a != b else None for b in points]
                          for a in points]
        return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('pbf', type=Path)
    parser.add_argument('acquired', type=date.fromisoformat)
    args = parser.parse_args()
    rows = json.loads((ROOT / 'content/road-markers.json').read_text())
    points = [START] + [r['coords'] for r in rows if r['coords'] and not r.get('base_only')]
    data = generate(args.pbf, args.acquired, points)
    if not any(any(data[m][0]) for m in ('pedestrian', 'bicycle')):
        sys.exit('No usable routes from start; previous file retained')
    (ROOT / 'assets/road-routes.json').write_text(json.dumps(data, separators=(',', ':')))
