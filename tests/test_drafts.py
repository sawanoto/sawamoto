"""Exercise the actual build in an isolated copy of the site's inputs."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SLUG = "while-clouds-change-color"
TITLE = "雲が色を変えるあいだに"


class DraftBuildTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for folder in ("content", "assets"):
            shutil.copytree(ROOT / folder, self.root / folder)
        for name in ("build.py", "gallery.py", "patterns.py", "discovery.py", "kigo.py", "game_history.py", "life_timeline.py", "road_markers.py", "works_catalog.py", "google9f55b9147023d4f7.html"):
            shutil.copy(ROOT / name, self.root / name)
        self.article = self.root / "content/writing" / "2026-10-17-while-clouds-change-color.md"
        _, metadata, self.body = self.article.read_text().split("---", 2)
        self.metadata = json.loads(metadata)

    def save(self):
        self.article.write_text("---\n" + json.dumps(self.metadata) + "\n---" + self.body)

    def build(self):
        return subprocess.run([sys.executable, "build.py"], cwd=self.root,
                              capture_output=True, text=True)

    def assert_hidden(self):
        out = self.root / "dist"
        self.assertFalse((out / "writing" / SLUG).exists())
        for file in out.rglob("*"):
            if file.is_file():
                data = file.read_bytes()
                self.assertNotIn(SLUG.encode(), data, str(file))
                self.assertNotIn(TITLE.encode(), data, str(file))
                self.assertNotIn("朝、走りながら空を見上げる。".encode(), data, str(file))
        self.assertFalse(list(out.rglob("*.md")))

    def test_draft_leaves_public_output_unchanged(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_hidden()
        out = self.root / "dist"
        before = {str(p.relative_to(out)): p.read_bytes() for p in out.rglob("*") if p.is_file()}
        self.article.unlink()
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        after = {str(p.relative_to(out)): p.read_bytes() for p in out.rglob("*") if p.is_file()}
        self.assertEqual(before, after)

    def test_explicit_publish_then_return_to_draft_removes_stale_page(self):
        # Keep this fixture in the homepage's latest three as real articles grow.
        self.metadata.update(draft=False, published="9999-12-31")
        self.save()
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        out = self.root / "dist"
        self.assertTrue((out / "writing" / SLUG / "index.html").exists())
        for path in ("index.html", "writing/index.html", "sitemap.xml"):
            self.assertIn(SLUG, (out / path).read_text())
        self.metadata["draft"] = True
        self.save()
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_hidden()

    def test_writing_cards_use_publication_then_visit_date(self):
        # An older visit published later must precede a newer visit published earlier.
        fixtures = [
            ("zzz-old-visit", "9999-12-30", "2000-01-01"),
            ("aaa-new-visit", "9999-12-30", "2000-01-02"),
            ("latest-publication", "9999-12-31", "1999-01-01"),
        ]
        for slug, published, visit in fixtures:
            metadata = dict(slug=slug, id=slug, title=slug, published=published,
                            visit_date=visit, period=f"{visit}訪問")
            (self.root / "content/writing" / f"{published}-{slug}.md").write_text(
                "---\n" + json.dumps(metadata) + "\n---\n本文\n")
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        for path in ("index.html", "writing/index.html"):
            html = (self.root / "dist" / path).read_text()
            positions = [html.index(f'writing/{slug}/') for slug in
                         ("latest-publication", "aaa-new-visit", "zzz-old-visit")]
            self.assertEqual(positions, sorted(positions))
            self.assertIn("9999-12-31 · 公開 · 1999-01-01訪問", html)

    def test_non_boolean_draft_fails_closed(self):
        for value in ("true", "false", "", 0, 1, None):
            with self.subTest(value=value):
                self.metadata["draft"] = value
                self.save()
                result = self.build()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("draft must be a JSON boolean", result.stderr)

    def test_source_rename_preserves_every_generated_file(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        out = self.root / "dist"
        before = {p.relative_to(out): p.read_bytes() for p in out.rglob("*") if p.is_file()}
        article = self.root / "content/writing/2026-10-19-nihon-buyou.md"
        article.rename(article.with_name("2099-01-01-another-source-name.md"))
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        after = {p.relative_to(out): p.read_bytes() for p in out.rglob("*") if p.is_file()}
        self.assertEqual(before, after)

    def test_legacy_filename_fallback_preserves_public_url(self):
        self.metadata.pop("slug")
        self.metadata.update(draft=False, published="9999-12-31")
        self.article.rename(self.article.with_name(f"{SLUG}.md"))
        self.article = self.article.with_name(f"{SLUG}.md")
        self.save()
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.root / "dist/writing" / SLUG / "index.html").exists())

    def test_invalid_and_duplicate_public_slugs_fail(self):
        self.metadata["draft"] = False
        for slug in ("../escape", "", None, 123, "support-center-music-therapy-2026"):
            with self.subTest(slug=slug):
                self.metadata["slug"] = slug
                self.save()
                result = self.build()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Duplicate content slug" if slug == "support-center-music-therapy-2026"
                              else "Use an ASCII slug", result.stderr)

    def test_public_reference_to_draft_fails_build(self):
        work = self.root / "content/writing/2026-11-29-sono-inu-wo-kudasai.md"
        _, metadata, body = work.read_text().split("---", 2)
        data = json.loads(metadata)
        self.assertFalse(data.get("draft", False))
        data["article_ids"] = [SLUG]
        work.write_text("---\n" + json.dumps(data) + "\n---" + body)
        result = self.build()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"Unknown related ID: {SLUG}", result.stderr)


if __name__ == "__main__":
    unittest.main()
