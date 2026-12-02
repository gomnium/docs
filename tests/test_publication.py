"""Exercise the publication boundary through staging, Zensical and portal search."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urlsplit
from xml.etree import ElementTree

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
                self.assertIn("Public fixture content", (site / "getting-started/index.html").read_text())
                self.assertIn("Public fixture content", (site / "search.json").read_text())
                self.assertIn("Public fixture content", (output / "portal/search.json").read_text())
                self.assertIn("/getting-started/", (site / "sitemap.xml").read_text())
                for path in output.rglob("*"):
                    if path.is_file():
                        self.assertNotIn(marker.encode(), path.read_bytes(), str(path))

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
