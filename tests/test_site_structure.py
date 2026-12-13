"""Protect migrated content, local resources, and individual catalog pricing."""
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import unittest
from urllib.parse import unquote, urlsplit

import build
from works_catalog import render_work

ROOT = Path(__file__).resolve().parents[1]


class Links(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.targets = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in {'href', 'src'} and value:
                self.targets.append(value)


class SiteStructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build.build()

    def test_local_resources_and_links_exist(self):
        for file in (ROOT / 'dist').rglob('*.html'):
            for target in Links(file.read_text()).targets:
                url = urlsplit(target)
                if url.scheme or not url.path.startswith(build.BASE):
                    continue
                path = ROOT / 'dist' / unquote(url.path[len(build.BASE):])
                if url.path.endswith('/'):
                    path /= 'index.html'
                self.assertTrue(path.is_file(), f'{file}: {target}')

    def test_moved_articles_keep_media_metadata_and_dates_unknown(self):
        migrated = [x for x in build.WRITING if x.get('legacy_work_slug')]
        self.assertEqual(len(migrated), 6)
        sitemap = (ROOT / 'dist/sitemap.xml').read_text()
        for item in migrated:
            slug = item['slug']
            self.assertNotIn('published', item)
            article = (ROOT / f'dist/writing/{slug}/index.html').read_text()
            self.assertIn(build.e(item['title']), article)
            self.assertIn(f'{build.ORIGIN}{build.local(f"writing/{slug}/")}', sitemap)
            self.assertNotIn(f'<loc>{build.ORIGIN}{build.local(f"works/{slug}/")}</loc>', sitemap)
            old = (ROOT / f'dist/works/{slug}/index.html').read_text()
            self.assertIn(build.local(f'writing/{slug}/'), old)
            for video in item.get('videos', []):
                if video.get('youtube_id'):
                    self.assertIn(video['youtube_id'], article)
            if item.get('interactive_url'):
                self.assertIn(html.escape(item['interactive_url'], quote=True), article)

    def test_catalog_prices_never_derive_from_duration(self):
        data = json.loads((ROOT / 'content/works-catalog.json').read_text())
        sample = {**data['works'][0], 'fixedBasePrice': None, 'productionMinutes': 60, 'materialCost': 100}
        rendered = render_work(sample, build.e, build.image_url)
        self.assertIn('価格未設定', rendered)
        self.assertNotIn('1,100円', rendered)
        self.assertNotIn('友人・知人価格', rendered)
        self.assertNotIn('現物の販売状況', rendered)
        self.assertNotIn('受注制作', rendered)
