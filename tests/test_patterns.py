import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from patterns import catalog_order, progress_digest, render_patterns, row_labels, summary, validate

ROOT = Path(__file__).resolve().parents[1]


class PatternTests(unittest.TestCase):
    def setUp(self):
        self.sample = json.loads((ROOT / 'docs/pattern-example.json').read_text(encoding='utf8'))

    def test_display_edits_preserve_progress(self):
        groups = self.sample['groups']
        key = progress_digest(groups)
        groups[0].update(shortName='左袖', tip='往復編み')
        step = groups[0]['steps'][0]
        step['short'] = 'メリヤス'
        self.assertEqual(key, progress_digest(groups))
        step['stitches'] += 1
        self.assertNotEqual(key, progress_digest(groups))

    def test_chain_is_not_a_row(self):
        for start in (1, 2):
            steps = [{'row': r} for r in ('鎖', start, start + 1, '続き')]
            self.assertEqual(row_labels(steps), ['作り鎖', '1', '2', '続き'])
        self.assertEqual(row_labels([{'row': '11'}]), ['11'])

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

    def test_catalog_uses_production_then_planned_dates(self):
        photos = {'a': {'date': '2026-12-17'}, 'b': {'date': '2026-12-13'}}
        items = [
            dict(slug='future', status='未検証', planned='2026-12-25'),
            dict(slug='unknown', status='制作確認済み', created='2025-01-01'),
            dict(slug='next', status='未検証', planned='2026-12-01'),
            dict(slug='done', status='要改善', galleryIds=['a']),
            dict(slug='revised', status='未検証', galleryIds=['a', 'b'], updated='2027-01-01'),
            dict(slug='dated', status='制作確認済み', completed='2026-12-15'),
        ]
        items.sort(key=lambda p: catalog_order(p, photos))
        self.assertEqual([p['slug'] for p in items],
                         ['revised', 'dated', 'done', 'unknown', 'next', 'future'])

    def test_preview_replaced_by_gallery_photo(self):
        pattern = dict(self.sample, slug='star', previewImage='assets/images/patterns/star.webp')
        pages = {}

        def render():
            render_patterns(ROOT / 'content', pages.__setitem__, lambda t, d, path, body, **kw: body,
                            str, '', patterns=[pattern])
            return pages['patterns'], pages['patterns/star']

        for html in render():
            self.assertIn('完成イメージ', html)
        pattern['completed'] = '2027-01-01'
        for html in render():
            self.assertNotIn('完成イメージ', html)
        del pattern['completed']
        pattern['galleryIds'] = ['481e91e4-445e-4a02-a37e-c89241b15c3b']
        for html in render():
            self.assertIn('作品写真', html)
            self.assertNotIn('完成イメージ', html)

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
            self.assertIn('<small>未検証</small>', body)
            self.assertNotIn('AIと共同', body)
            self.assertNotIn('AIと共同', pages['patterns'])
            self.assertNotIn('総目数', body)
            self.assertNotIn('<img', body)
            self.assertEqual(body.count('<table>'), 3)
