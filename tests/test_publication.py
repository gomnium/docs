"""Exercise the publication boundary through staging, Zensical and portal search."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urlsplit
from xml.etree import ElementTree

from mcp_catalog import page_sections, write_mcp_catalog
from build import LEGACY_GUIDES, PROJECT_SITES, stage_public_docs, write_search_index


class Publication(unittest.TestCase):
    def test_internal_material_stays_out_of_the_artifact(self):
        for migrated in (False, True):
            with self.subTest(migrated=migrated), tempfile.TemporaryDirectory() as work:
                source = Path(work) / "source"
                stage = Path(work) / "stage"
                stage.mkdir()
                public = source / ("docs/public" if migrated else "docs")
                public.mkdir(parents=True)
                for name in LEGACY_GUIDES["Gomnium"]:
                    (public / name).write_text("# Public guide\n\nPublic fixture content.")
                marker = "internal-publication-canary"
                for name in ("docs/internal/adr/record.md", "docs/internal/assets/notes.txt",
                             "docs/decisions/old.md", "docs/unlisted.txt"):
                    file = source / name
                    file.parent.mkdir(parents=True, exist_ok=True)
                    file.write_text(marker)
                (public / "internal-link.txt").symlink_to(source / "docs/internal/assets/notes.txt")
                stage_public_docs("Gomnium", source, stage / "docs", "test-revision")
                self.assertEqual({p.name for p in (stage / "docs").iterdir()}, set(LEGACY_GUIDES["Gomnium"]))

                output = stage / "published"
                site = output / "gomnium"
                (stage / "zensical.toml").write_text(
                    '[project]\nsite_name = "Fixture"\nsite_url = "https://example.test/preview/gomnium/"\n'
                    'site_dir = "published/gomnium"\n'
                )
                subprocess.run([sys.executable, "-m", "zensical", "build", "--clean", "--strict"],
                               cwd=stage, check=True)
                (output / "portal").mkdir()
                write_search_index(output, {"Gomnium": "Framework"})
                write_mcp_catalog(output, stage, ["gomnium"], {"framework": {}})
                self.assertIn("Public fixture content", (site / "getting-started/index.html").read_text())
                self.assertIn("Public fixture content", (site / "search.json").read_text())
                self.assertIn("Public fixture content", (output / "portal/search.json").read_text())
                self.assertIn("/getting-started/", (site / "sitemap.xml").read_text())
                for path in output.rglob("*"):
                    if path.is_file():
                        self.assertNotIn(marker.encode(), path.read_bytes(), str(path))

    def test_current_mcp_catalog(self):
        catalog = json.loads(Path("site/portal/mcp.json").read_text())
        rows = {item["id"]: item for item in catalog["sections"]}
        self.assertEqual(len(rows), len(catalog["sections"]))
        for row in rows.values():
            self.assert_public_location(row["id"])
            source = catalog["projects"][row["project"]]
            self.assertRegex(source["commit"], r"^[0-9a-f]{40,64}$")
            self.assertIsInstance(source["dirty"], bool)
            self.assertTrue(source["version"])
        for slug, project in PROJECT_SITES.items():
            published = json.loads((Path("site") / slug.lower() / "version.json").read_text())
            source = catalog["projects"][project.lower()]
            self.assertEqual((source["revision"], source["commit"]), (published["tag"], published["commit"]))
        for path, owner in [("gomnium/vue/", "vue"), ("gomnium/plugin-monitor/", "plugin-administration"),
                            ("gomnium/contributing/development-setup/", "docs"),
                            ("gomnium/reference/cache/", "framework")]:
            self.assertEqual(rows[path]["project"], owner)
    def test_mcp_markdown_uses_only_the_published_article(self):
        with tempfile.TemporaryDirectory() as work:
            page = Path(work) / "index.html"
            page.write_text('<nav>outside article</nav><article><h1>Root</h1>'
                            '<p>Root body.</p><h2 id="ttl">TTL</h2>'
                            '<div class="language-go"><pre><code>if ttl &lt; 0 {}</code></pre></div>'
                            '<table><tr><th>Setting</th><th>Effect</th></tr>'
                            '<tr><td>TTL</td><td>Expiry</td></tr></table></article>')
            sections = page_sections(page, {"ttl"})
        self.assertEqual(sections[""], "Root body.")
        self.assertIn("```go\nif ttl < 0 {}\n```", sections["ttl"])
        self.assertIn("| Setting | Effect |\n| --- | --- |\n| TTL | Expiry |", sections["ttl"])

    def test_imported_project_adopts_published_revision_for_matching_commit(self):
        with tempfile.TemporaryDirectory() as work:
            output = Path(work)
            (output / "portal").mkdir()
            plugin = output / "gomnium/plugin-monitor"
            plugin.mkdir(parents=True)
            (plugin.parent / "search.json").write_text('{"items":[]}')
            manifest = plugin / "version.json"
            metadata = {"plugin-administration": {"commit": "abc", "revision": "main.abc",
                                                   "version": "main.abc", "versionSource": "build"}}
            for commit, expected in [("old", "main.abc"), ("abc", "plugin-build.12")]:
                manifest.write_text(json.dumps({"commit": commit, "tag": "plugin-build.12"}))
                write_mcp_catalog(output, output, ["gomnium"], metadata)
                catalog = json.loads((output / "portal/mcp.json").read_text())
                self.assertEqual(catalog["projects"]["plugin-administration"]["version"], expected)

    def test_published_routes(self):
        output = Path("site")
        for project in PROJECT_SITES:
            site = output / project.lower()
            self.assertFalse((site / "internal").exists())
            index = json.loads((site / "search.json").read_text())
            locations = [row["location"] for row in index["items"]]
            sitemap = ElementTree.parse(site / "sitemap.xml")
            locations.extend(node.text for node in sitemap.findall(".//{*}loc"))
            for location in locations:
                self.assert_public_location(location)
        self.assertFalse((output / "gomlin/decisions").exists())
        for row in json.loads((output / "portal/search.json").read_text()):
            self.assert_public_location(row[1])

    def assert_public_location(self, location):
        parts = urlsplit(location).path.split("/")
        self.assertNotIn("internal", parts, location)
        self.assertNotIn("decisions", parts, location)
