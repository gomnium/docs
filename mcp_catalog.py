"""Export rendered, public documentation sections for the documentation MCP."""
from collections import defaultdict
from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree as ET


class Article(HTMLParser):
    """Keep only the rendered article, including the framework's landing content."""
    void = set("area base br col embed hr img input link meta param source track wbr".split())

    def __init__(self):
        super().__init__()
        self.root = ET.Element("article")
        self.stack = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if not self.stack:
            if tag == "article" or (attrs.get("data-md-component") == "content"
                                    and "md-typeset" in attrs.get("class", "").split()):
                self.stack.append(self.root)
            return
        elem = ET.SubElement(self.stack[-1], tag, attrs)
        if tag not in self.void:
            self.stack.append(elem)

    def handle_endtag(self, tag):
        if tag in self.void or not self.stack:
            return
        if len(self.stack) == 1 and tag in {"article", "div"}:
            self.stack.clear()
        elif self.stack[-1].tag == tag:
            self.stack.pop()

    def handle_data(self, data):
        if self.stack:
            parent = self.stack[-1]
            if len(parent):
                parent[-1].tail = (parent[-1].tail or "") + data
            else:
                parent.text = (parent.text or "") + data


def markdown(node, language=""):
    tag = node.tag
    classes = node.get("class", "").split()
    if tag in {"script", "style", "button", "nav"} or {"docs-contribute", "headerlink"}.intersection(classes):
        return ""
    if tag == "pre":
        code = "".join(node.itertext()).rstrip("\n")
        fence = "`" * max(3, 1 + max(map(len, re.findall(r"`+", code)), default=0))
        return f"\n\n{fence}{language}\n{code}\n{fence}\n\n"
    if tag == "table":
        rows = []
        for tr in node.iter("tr"):
            cells = [markdown(cell).strip().replace("|", r"\|").replace("\n", " ") for cell in tr
                     if cell.tag in {"th", "td"}]
            if cells:
                rows.append("| " + " | ".join(cells) + " |")
                if len(rows) == 1:
                    rows.append("| " + " | ".join(["---"] * len(cells)) + " |")
        return "\n\n" + "\n".join(rows) + "\n\n"
    if "tabbed-set" in classes:
        labels = node.findall("./div[@class='tabbed-labels']/label")
        panels = node.findall("./div[@class='tabbed-content']/div")
        if labels and len(labels) == len(panels):
            return "\n\n".join(f"**{''.join(label.itertext())}**\n\n{markdown(panel).strip()}"
                               for label, panel in zip(labels, panels))
    language = next((c.removeprefix("language-") for c in classes if c.startswith("language-")), language)
    body = (node.text or "") + "".join(markdown(child, language) + (child.tail or "") for child in node)
    if tag == "code":
        fence = "`" * (1 + max(map(len, re.findall(r"`+", body)), default=0))
        return fence + body + fence
    if tag == "a" and node.get("href") and body.strip():
        return f"[{body}]({node.get('href')})"
    if tag == "strong":
        return f"**{body}**"
    if tag == "li":
        return "\n- " + body.strip()
    if tag == "br":
        return "\n"
    if tag in {"p", "div", "ul", "ol", "blockquote"}:
        return "\n\n" + body.strip() + "\n\n"
    return body


def page_sections(page, anchors):
    article = Article()
    article.feed(page.read_text())
    sections = defaultdict(list)
    current = ""

    def visit(node):
        nonlocal current
        if re.fullmatch(r"h[1-6]", node.tag) and node.get("id") in anchors:
            current = node.get("id")
        elif node.tag == "h1" and not current:
            return  # The root search entry supplies the title.
        elif any(re.fullmatch(r"h[1-6]", el.tag) and el.get("id") in anchors for el in node.iter()):
            for child in node:
                visit(child)
        else:
            sections[current].append(markdown(node))

    for node in article.root:
        visit(node)
    return {anchor: "\n\n".join(piece.strip() for piece in pieces if piece.strip())
            for anchor, pieces in sections.items()}


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()


def project_info(repo, slug):
    commit = git(repo, "rev-parse", "HEAD")
    tags = git(repo, "tag", "--points-at", commit, "--sort=-version:refname").splitlines()
    release = next((tag for tag in tags if re.fullmatch(r"v?\d+\.\d+\.\d+(?:[-+][\w.+-]+)?", tag)), None)
    package = repo / "package.json"
    declared = json.loads(package.read_text()).get("version") if package.is_file() else None
    revision = "main." + commit[:8]
    return {"repository": f"https://github.com/gomnium/{slug}", "commit": commit,
            "revision": revision, "version": declared or release or revision,
            "versionSource": "package.json" if declared else "tag" if release else "build",
            "dirty": bool(git(repo, "status", "--porcelain", "--untracked-files=normal"))}


def write_mcp_catalog(output, root, projects, metadata):
    # Imported guides can acquire their own published version.json independently
    # of this server. Accept a publisher's label only for the indexed commit.
    version_pages = {slug: "framework" if slug == "gomnium" else slug for slug in projects}
    version_pages.update({"gomnium/vue": "vue", "gomnium/plugin-monitor": "plugin-administration"})
    for page, project in version_pages.items():
        manifest = output / page / "version.json"
        if project not in metadata or not manifest.is_file():
            continue
        published = json.loads(manifest.read_text())
        source = metadata[project]
        if published.get("commit") == source.get("commit") and published.get("tag"):
            source["revision"] = published["tag"]
            if source["versionSource"] == "build":
                source["version"] = source["revision"]
    rows = []
    for slug in projects:
        site = output / slug
        pages = defaultdict(list)
        for item in json.loads((site / "search.json").read_text())["items"]:
            pages[item["location"].partition("#")[0]].append(item)
        for path, items in pages.items():
            project = "framework" if slug == "gomnium" else slug
            # The publisher owns pages supplied by an overlay or its public guides.
            sources = [root / "sites" / slug / "docs"]
            if slug == "gomnium":
                sources.append(root / "docs/public")
            doc = Path(path or ".")
            candidates = [doc / "index.md", doc.with_suffix(".md")] if path else [Path("index.md")]
            if any((directory / file).is_file() for directory in sources for file in candidates):
                project = "docs"
            if slug == "gomnium" and path in {"vue/", "plugin-monitor/"}:
                project = "vue" if path == "vue/" else "plugin-administration"
            anchors = {item["location"].partition("#")[2] for item in items} - {""}
            bodies = page_sections(site / path / "index.html", anchors)
            for item in items:
                anchor = item["location"].partition("#")[2]
                plain = unescape(re.sub(r"<[^>]*>", " ", item["text"])).strip()
                body = bodies.get(anchor) or plain
                rows.append({"title": unescape(item["title"]), "id": slug + "/" + item["location"],
                             "level": item["level"], "project": project, "body": body})
    for title, path, text in [("Gomnium", "", "Projects and documentation"), ("Plugins", "plugins/", "Monitor and extensions")]:
        rows.append({"title": title, "id": path, "level": 1, "project": "docs", "body": text})
    snapshot = {"builtAt": datetime.now(timezone.utc).isoformat(), "projects": metadata, "sections": rows}
    (output / "portal/mcp.json").write_text(json.dumps(snapshot, ensure_ascii=False))
