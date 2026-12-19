import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from patterns import render_patterns, summary, validate

ROOT = Path(__file__).resolve().parents[1]


class PatternTests(unittest.TestCase):
    def setUp(self):
        self.sample = json.loads((ROOT / 'docs/pattern-example.json').read_text(encoding='utf8'))

    def test_totals(self):
        bell = json.loads((ROOT / 'content/patterns/christmas-bell.json').read_text(encoding='utf8'))
        self.assertEqual(summary(bell['groups'][0]['steps']), '180目')
        self.assertEqual(summary([s for g in self.sample['groups'] for s in g['steps']]), '160目＋未集計あり')

    def test_invalid_data(self):
        step = self.sample['groups'][0]['steps'][0]
        for change in (dict(row="1〜5"), dict(id='sew'), dict(stitches=-1), dict(rows=0), dict(stitches=True)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                step.update(change)
                validate(self.sample, set(), set(), {})
            self.setUp()
            step = self.sample['groups'][0]['steps'][0]

    def test_schedule_and_unverified(self):
        with TemporaryDirectory() as folder:
            content = Path(folder)
            (content / 'patterns').mkdir()
            early = dict(id='early', slug='early', title='先の作品', version=1, status='制作予定', planned='2027-01-01')
            for p in (early, self.sample):
                (content / 'patterns' / (p['slug'] + '.json')).write_text(json.dumps(p))
            pages = {}
            render_patterns(content, pages.__setitem__, lambda t, d, path, body, **kw: body, str, '')
            plans = pages['patterns/plans']
            self.assertLess(plans.index('先の作品'), plans.index('記入例'))
            self.assertNotIn('patterns/early', pages)
            body = pages['patterns/sample-sleeves']
            self.assertIn('確認していない', body)
            self.assertIn('AIと共同', body)
            self.assertNotIn('<img', body)
            self.assertEqual(body.count('<table>'), 3)
