"""Check the published HTML after running zensical build."""
import json
import os
import subprocess
import tempfile
import tomllib
import unittest
from html.parser import HTMLParser
from pathlib import Path

from roadmap import read_milestones


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.download_links = []
        self.in_downloads = False
        self.download_label = None
        self.dates = []
        self.articles = 0
        self.feed(path.read_text())

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.links.append(attrs)
            if self.in_downloads:
                self.download_label = []
                self.download_links.append((self.download_label, attrs["href"]))
        elif tag == "details":
            self.in_downloads = "landing-downloads" in attrs.get("class", "").split()
        elif tag == "time":
            self.dates.append(attrs.get("datetime"))
        elif tag == "article":
            self.articles += 1

    def handle_data(self, text):
        if self.download_label is not None and text.strip():
            self.download_label.append(text.strip())

    def handle_endtag(self, tag):
        if tag == "a":
            self.download_label = None
        elif tag == "details":
            self.in_downloads = False


class DocumentationSite(unittest.TestCase):
    def test_landing_leads_to_guide(self):
        page = Page(Path("site/index.html"))
        self.assertTrue(any(a.get("class") == "site-brand" for a in page.links))
        self.assertEqual(page.articles, 0)
        guide, = [a for a in page.links if a.get("class") == "landing-guide"]
        self.assertEqual((Path("site") / guide["href"]).resolve(), Path("site/guide").resolve())
        topics = [a["href"] for a in page.links if a.get("class") == "landing-docs-link"]
        self.assertEqual(topics, ["getting-started/", "features/issues/", "reference/"])
        for target in topics:
            self.assertTrue((Path("site") / target / "index.html").is_file(), target)
        self.assertIn("getting-started/", [a.get("href") for a in page.links])
        self.assertTrue(any(a.get("href") == "https://zensical.org/" for a in page.links))

    def test_hero_repository_and_roadmap(self):
        page = Page(Path("site/index.html"))
        repository = [a["href"] for a in page.links if a.get("class") == "landing-repo"]
        self.assertEqual(repository, ["https://github.com/gomnium/gomlin"])
        self.assertEqual(page.dates, [])

    def test_download_follows_documentation_and_repository(self):
        html = Path("site/index.html").read_text()
        guide = html.index('class="landing-guide"')
        repo = html.index('class="landing-repo"')
        download = html.index('<details class="landing-downloads">')
        self.assertIn("Read the docs", html[guide:repo])
        self.assertIn("GitHub", html[repo:download])
        disclosure = html[download:html.index("</details>", download)]
        self.assertIn("<summary>Download", disclosure)
        self.assertIn("Client and server", disclosure)

    def test_download_offers_each_build_for_its_platform(self):
        page = Page(Path("site/index.html"))
        base = "https://github.com/gomnium/Gomlin/releases/latest/download/"
        self.assertEqual([(" ".join(label), href) for label, href in page.download_links], [
            ("Windows x64", base + "gomlin-windows-amd64.zip"),
            ("macOS Apple silicon", base + "gomlin-darwin-arm64.tar.gz"),
            ("macOS Intel", base + "gomlin-darwin-amd64.tar.gz"),
            ("Linux x64", base + "gomlin-linux-amd64.tar.gz"),
        ])

    def test_roadmap_sorts_dates_and_preserves_ties(self):
        rows = [
            {"date": "2027-03-15", "title": "Later", "description": "Third"},
            {"date": "2027-01-15", "title": 'First "preview"', "description": "First"},
            {"date": "2027-01-15", "title": "Second", "description": "Second"},
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "roadmap.json"
            path.write_text(json.dumps({"enabled": True, "milestones": rows}))
            ordered = read_milestones(path)
            self.assertEqual([row["title"] for row in ordered], ['First "preview"', "Second", "Later"])
            path.write_text('{"enabled": false, "milestones": []}')
            self.assertEqual(read_milestones(path), [])
            rows[0]["date"] = "2027-02-30"
            path.write_text(json.dumps({"enabled": True, "milestones": rows}))
            with self.assertRaises(ValueError):
                read_milestones(path)

    def test_hero_explains_the_product_before_the_animation(self):
        html = Path("site/index.html").read_text()
        project = tomllib.loads(Path("zensical.toml").read_text())["project"]
        lead = f'<p class="landing-description">{project["site_description"]}</p>'
        self.assertIn(lead, html)
        self.assertLess(html.index(lead), html.index('class="landing-copy"'))

    def test_version_points_to_published_commit(self):
        html = Path("site/index.html").read_text()
        sha = json.loads(Path("site/version.json").read_text())["commit"]
        self.assertIn(f"<code>{sha[:8]}</code>", html)
        self.assertIn(f'href="https://github.com/gomnium/gomlin/commit/{sha}"', html)

    def test_each_topic_links_to_its_own_source(self):
        project = tomllib.loads(Path("zensical.toml").read_text())["project"]
        edit_base = project["repo_url"] + "/" + project["edit_uri"]
        for source in Path("docs").rglob("*.md"):
            if source == Path("docs/index.md"):
                continue
            with self.subTest(source=source):
                relative = source.relative_to("docs")
                path = relative.parent if source.stem == "index" else relative.with_suffix("")
                page = Page(Path("site") / path / "index.html")
                edits = [a["href"] for a in page.links if a.get("rel") == "edit"]
                self.assertEqual(edits, [edit_base + relative.as_posix()])
