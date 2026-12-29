import json
from pathlib import Path
import unittest

from road_markers import render_markers


class RoadMarkersTest(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads((Path(__file__).parents[1] / "content/road-markers.json").read_text(encoding="utf-8"))
        for row in self.rows:
            row["visit"] = None

    def render(self):
        return render_markers(self.rows, lambda path: "/sawamoto/" + path)

    def test_map(self):
        html = self.render()
        self.assertIn("0 / 25 地点（0%）", html)
        self.assertEqual(html.count('class="road-info"'), 27)
        self.assertLess(html.index('訪問記録'), html.index('id="road-map"'))
        self.assertLess(html.index('id="road-map"'), html.index('福島市と旧町村'))
        self.assertNotIn('<form', html)
        self.assertNotIn('road-tours', html)
        located = sum(bool(row["coords"]) for row in self.rows)
        self.assertEqual(html.count("data-position="), located)
        self.assertEqual(html.count("maps/search"), located)
        self.assertRegex(html, r'class="unknown">\s*<summary>瀬上町')

    def test_visit(self):
        visit = {"date": "2027-01-02", "note": "感想\n次の段落", "photos": [{"path": "assets/a.jpg", "alt": "石柱"}]}
        self.rows[0]["visit"] = self.rows[-1]["visit"] = visit
        html = self.render()
        self.assertIn("1 / 25 地点（4%）", html)
        self.assertIn('class="visited" data-position=', html)
        self.assertIn('/sawamoto/assets/a.jpg', html)
        self.assertIn('<time datetime="2027-01-02">2027年1月2日</time>', html)
        self.assertIn("<p>感想</p><p>次の段落</p>", html)
