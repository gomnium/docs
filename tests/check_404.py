"""Verify the recovery links and assets of every 404 in the assembled Pages artifact."""
import sys
import tomllib
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit


class ErrorPage(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.bases = []
        self.links = set()
        self.assets = set()
        self.in_main = False
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "main":
            self.in_main = True
        elif tag == "base":
            self.bases.append(attrs["href"])
        elif tag == "a" and self.in_main:
            self.links.add(attrs["href"])
        elif tag == "link":
            self.assets.add(attrs["href"])
        elif tag in {"img", "script"} and "src" in attrs:
            self.assets.add(attrs["src"])

    def handle_endtag(self, tag):
        if tag == "main":
            self.in_main = False


def check(output, root, slug, guide, favicon):
    page = ErrorPage(output / slug / "404.html")
    prefix = root + (slug + "/" if slug else "")
    if page.bases != [prefix]:
        raise ValueError(f"{slug}/404.html: expected base {prefix}, got {page.bases}")
    if page.links != {"./", guide}:
        raise ValueError(f"Unexpected 404 navigation: {page.links}")
    if page.assets != {favicon, root + "portal/site.css", root + "portal/site.js"}:
        raise ValueError(f"Unexpected 404 assets: {page.assets}")
    # Pages serves the organization error page at the originally requested URL.
    base = urljoin("https://example.test/removed/nested/page", page.bases[0])
    for href in page.links | page.assets:
        resolved = urlsplit(urljoin(base, href))
        if resolved.netloc != "example.test" or not resolved.path.startswith(root):
            raise ValueError(f"404 target leaves the Pages deployment: {href}")
        destination = output / resolved.path.removeprefix(root)
        if destination.is_dir():
            destination /= "index.html"
        if not destination.is_file():
            raise ValueError(f"Missing 404 target: {destination}")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    root = sys.argv[2]
    check(output, root, "", "./#projects", "gomnium/assets/favicon.svg")
    for config in sys.argv[3:]:
        project = tomllib.loads(Path(config).read_text(encoding="utf-8"))["project"]
        check(output, root, project["extra"]["project_slug"],
              project["extra"]["landing"]["guide"], project["theme"]["favicon"])
