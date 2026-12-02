"""Assemble the public project guides and render one GitHub Pages artifact."""
import argparse
from jinja2 import Environment, FileSystemLoader, select_autoescape
from html import unescape
import json
import os
from pathlib import Path
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

from roadmap import read_milestones

ROOT = Path(__file__).resolve().parent
PROJECTS = ("Gomnium", "Gomlin", "Skeleton", "Vue", "plugin-monitor")


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()


def import_readme(source, path, output, repo):
    """Keep links from imported README files relative to their original source."""
    def link(match):
        target = match[1]
        if target.startswith("#"):
            # GitHub and Zensical use different IDs for duplicate headings.
            return f"](https://github.com/gomnium/{repo}/blob/main/{path}{target})"
        if urlsplit(target).scheme or target.startswith(("/", "<")):
            return match[0]
        dest = posixpath.normpath(str(path.parent / target))
        return f"](https://github.com/gomnium/{repo}/blob/main/{dest})"

    body = (source / path).read_text()
    output.parent.mkdir(parents=True, exist_ok=True)
    edit = f"https://github.com/gomnium/{repo}/edit/main/{path}"
    output.write_text(f"---\nsource_edit: {edit}\n---\n\n" + re.sub(r"\]\(([^\s()]+)\)", link, body))


def checkout(sources, name):
    local = sources / name.lower()
    return local if local.is_dir() else sources / name


def framework_references(sources, docs):
    reference = docs / "modules.md"
    index = reference.read_text()
    for file in git(checkout(sources, "Gomnium"), "ls-files", "*/README.md").splitlines():
        p = Path(file)
        if 'internal' in p.parts or p.parts[0] == 'docs':
            continue
        target = Path("reference") / p.parent / "index.md"
        import_readme(checkout(sources, "Gomnium"), p, docs / target, "Gomnium")
        index = index.replace(f"https://github.com/gomnium/Gomnium/blob/main/{file}", str(target))
    reference.write_text(index)
    for repo in ("Vue", "plugin-monitor"):
        import_readme(checkout(sources, repo), Path("README.md"), docs / (repo.lower() + ".md"), repo)


def build_project(name, sources, stage, base_url):
    slug = name.lower()
    source = checkout(sources, name)
    docs = stage / "docs"
    shutil.copytree(source / "docs", docs)
    shutil.copytree(ROOT / "sites" / slug, stage, dirs_exist_ok=True)
    shutil.copytree(ROOT / "shared/overrides", stage / "overrides", dirs_exist_ok=True)
    if name == "Skeleton":
        shutil.copytree(source / "frontend/assets/desk", docs / "assets/images", dirs_exist_ok=True)
    if name == "Gomnium":
        framework_references(sources, docs)
    sha = git(source, "rev-parse", "HEAD")
    run = int(os.environ.get("GITHUB_RUN_ID", "0"))
    config = stage / "zensical.toml"
    content = config.read_text().replace("[project]\n", f'[project]\nsite_url = {json.dumps(base_url + slug + "/")}\n', 1)
    org_root = json.dumps(urlsplit(base_url).path or "/")
    content = content.replace("[project.extra]", f'[project.extra]\norg_root = {org_root}\nproject_slug = "{slug}"', 1)
    version = "main." + sha[:8]
    content += f'\n[project.extra.build]\nversion = "{version}"\nsha = "{sha}"\nshort_sha = "{sha[:8]}"\n'
    config.write_text(content)
    subprocess.run([sys.executable, "-m", "zensical", "build", "--clean", "--strict"], cwd=stage, check=True)
    (stage / "site/version.json").write_text(json.dumps(dict(project=slug, tag=version, commit=sha, pipeline=run)))
    subprocess.run([sys.executable, ROOT / "tests/check_404.py", stage], cwd=stage, check=True)
    if name == "Gomlin":
        subprocess.run([sys.executable, "-m", "unittest", "test_gomlin"], cwd=stage, check=True,
                       env={**os.environ, "PYTHONPATH": os.pathsep.join(map(str, (ROOT, ROOT / "tests")))})
    return stage / "site"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, help="directory with the five checked-out GitHub projects")
    parser.add_argument("--base-url", default="https://www.gomnium.dev/")
    args = parser.parse_args()
    base_url = args.base_url.rstrip("/") + "/"
    with tempfile.TemporaryDirectory() as work:
        temp = Path(work)
        sources = args.sources.resolve() if args.sources else temp / "sources"
        if not args.sources:
            sources.mkdir()
            for project in PROJECTS:
                subprocess.run(["git", "clone", "--quiet", "--depth=1", "--single-branch",
                                f"https://github.com/gomnium/{project}.git", sources / project], check=True)
        output = temp / "public"
        output.mkdir()
        for project in ("Gomnium", "Gomlin", "Skeleton"):
            site = build_project(project, sources, temp / project, base_url)
            shutil.copytree(site, output / project.lower())
        shutil.copytree(ROOT / "sites/portal", output / "portal")
        templates = Environment(loader=FileSystemLoader([ROOT / "sites", ROOT / "shared/overrides"]),
                                autoescape=select_autoescape(["html"]))
        roadmap = read_milestones(ROOT / "roadmap.json")
        for slug, template, title in [("", "index.html", "Gomnium · Projects and documentation"),
                                      ("plugins", "plugins.html", "Plugins · Gomnium")]:
            directory = output / slug
            directory.mkdir(exist_ok=True)
            html = templates.get_template(template).render(root=urlsplit(base_url).path, base_url=base_url,
                active=slug, canonical=base_url + (slug + "/" if slug else ""), title=title,
                milestones=roadmap)
            (directory / "index.html").write_text(html, encoding="utf-8")
        # Reuse the generated Zensical section indexes across the whole site.
        search = [["Gomnium", "", "Projects and documentation", "Organization"],
                  ["Plugins", "plugins/", "Monitor and extensions", "Organization"]]
        for project, name in [("gomnium", "Framework"), ("gomlin", "Gomlin"), ("skeleton", "Skeleton")]:
            for item in json.loads((output / project / "search.json").read_text())["items"]:
                plain = unescape(re.sub(r"<[^>]*>", " ", item["text"]))
                search.append([unescape(item["title"]), project + "/" + item["location"], plain, name])
        (output / "portal/search.json").write_text(json.dumps(search, ensure_ascii=False))
        shutil.copyfile(output / "gomnium/404.html", output / "404.html")
        shutil.rmtree(ROOT / "site", ignore_errors=True)
        shutil.copytree(output, ROOT / "site")


if __name__ == "__main__":
    main()
