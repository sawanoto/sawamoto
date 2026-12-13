"""Verify category series against real content and newly added articles."""
import unittest
from unittest.mock import patch

import build


class WritingSeriesTests(unittest.TestCase):
    def test_reading_category_is_complete_and_newest_first(self):
        series = build.series_by_id['reading']
        entries = build.series_entries(series)
        expected = [item for item in build.WRITING if item.get('category') == '読書エッセイ']
        self.assertEqual(entries, sorted(expected, key=lambda item: item['published'], reverse=True))
        self.assertGreaterEqual(len(entries), 3)
        self.assertNotIn('sakebi', [item['slug'] for item in entries])
        for item in entries:
            row = build.series_row(item, series)
            for value in (item['published'], build.e(item['title']), build.e(item['summary']),
                          build.local(f"writing/{item['slug']}/")):
                self.assertIn(value, row)

    def test_future_short_audio_review_is_selected_without_series_id(self):
        article = dict(slug='future-audio-note', title='短い感想', published='2099-01-01',
                       category='読書エッセイ', summary='聴いて考えたこと。')
        with patch.object(build, 'WRITING', build.WRITING + [article]):
            self.assertEqual(build.series_entries(build.series_by_id['reading'])[0], article)

    def test_visit_series_keeps_visit_dates_and_activity_titles(self):
        series = build.series_by_id['support-center-visits']
        entries = build.series_entries(series)
        expected = sorted([x for x in build.WRITING if x.get('series_id') == series['id']],
                          key=lambda x: x.get('visit_date', x.get('published', '')), reverse=True)
        self.assertEqual(entries, expected)
        for item in entries:
            row = build.series_row(item, series)
            self.assertIn(build.e(item['activity']), row)
            self.assertIn(build.e(item['visit_date']), row)


if __name__ == '__main__':
    unittest.main()
