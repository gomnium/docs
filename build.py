"""Assemble the public project guides and render one GitHub Pages artifact."""
import argparse
from jinja2 import Environment, FileSystemLoader, select_autoescape
import json
import os
from pathlib import Path
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from urllib.parse import urlsplit

from roadmap import roadmap_config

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
    landing = tomllib.loads(content)["project"]["extra"]["landing"]
    if path := landing.get("roadmap_file"):
        content += roadmap_config(stage / path)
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
        roadmap = json.loads((ROOT / "roadmap.json").read_text())
        for slug, template, title in [("", "index.html", "Gomnium · Projects and documentation"),
                                      ("plugins", "plugins.html", "Plugins · Gomnium")]:
            directory = output / slug
            directory.mkdir(exist_ok=True)
            html = templates.get_template(template).render(root=urlsplit(base_url).path, base_url=base_url,
                active=slug, canonical=base_url + (slug + "/" if slug else ""), title=title,
                milestones=[m for m in roadmap["milestones"] if not m.get("done")] if roadmap["enabled"] else [])
            (directory / "index.html").write_text(html, encoding="utf-8")
        shutil.copyfile(output / "gomnium/404.html", output / "404.html")
        shutil.rmtree(ROOT / "site", ignore_errors=True)
        shutil.copytree(output, ROOT / "site")


if __name__ == "__main__":
    main()
