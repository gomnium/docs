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
import tomllib
import tomli_w
from urllib.parse import urlsplit

from roadmap import read_milestones

ROOT = Path(__file__).resolve().parent
PROJECT_SITES = {"Gomnium": "Framework", "Gomlin": "Gomlin", "Skeleton": "Skeleton"}
README_PROJECTS = ("Vue", "plugin-monitor")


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
    for repo in README_PROJECTS:
        import_readme(checkout(sources, repo), Path("README.md"), docs / (repo.lower() + ".md"), repo)


def merge_settings(defaults, overrides):
    """Merge nested TOML tables. Project lists and scalar values replace defaults."""
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(defaults.get(key), dict):
            merge_settings(defaults[key], value)
        else:
            defaults[key] = value


def write_project_config(config, slug, base_url, sha, version):
    settings = tomllib.loads((ROOT / "shared/zensical.toml").read_text())
    project = settings["project"]
    overrides = tomllib.loads(config.read_text())
    merge_settings(project, overrides["project"])
    for palette in project["theme"]["palette"]:
        if "scheme" in palette:
            palette.update(overrides.get("palette_colors", {}))
    project["site_url"] = base_url + slug + "/"
    project["repo_url"] = f"https://github.com/gomnium/{slug}"
    project["extra"].update(
        org_root=urlsplit(base_url).path or "/",
        project_slug=slug,
        build={"version": version, "sha": sha, "short_sha": sha[:8]},
    )
    config.write_text(tomli_w.dumps(settings), encoding="utf-8")


def build_project(name, sources, stage, base_url):
    slug = name.lower()
    source = checkout(sources, name)
    docs = stage / "docs"
    shutil.copytree(source / "docs", docs)
    shutil.copytree(ROOT / "shared/assets", docs / "assets", dirs_exist_ok=True)
    shutil.copytree(ROOT / "sites" / slug, stage, dirs_exist_ok=True)
    shutil.copytree(ROOT / "shared/overrides", stage / "overrides", dirs_exist_ok=True)
    if name == "Gomnium":
        framework_references(sources, docs)
    sha = git(source, "rev-parse", "HEAD")
    run = int(os.environ.get("GITHUB_RUN_ID", "0"))
    version = "main." + sha[:8]
    write_project_config(stage / "zensical.toml", slug, base_url, sha, version)
    subprocess.run([sys.executable, "-m", "zensical", "build", "--clean", "--strict"], cwd=stage, check=True)
    (stage / "site/version.json").write_text(json.dumps(dict(project=slug, tag=version, commit=sha, pipeline=run)))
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
            for project in (*PROJECT_SITES, *README_PROJECTS):
                subprocess.run(["git", "clone", "--quiet", "--depth=1", "--single-branch",
                                f"https://github.com/gomnium/{project}.git", sources / project], check=True)
        output = temp / "public"
        output.mkdir()
        for project in PROJECT_SITES:
            site = build_project(project, sources, temp / project, base_url)
            shutil.copytree(site, output / project.lower())
        shutil.copytree(ROOT / "sites/portal", output / "portal")
        templates = Environment(loader=FileSystemLoader([ROOT / "sites", ROOT / "shared/overrides"]),
                                autoescape=select_autoescape(["html"]))
        root = urlsplit(base_url).path
        homepage = templates.get_template("index.html")
        roadmap = read_milestones(ROOT / "roadmap.json")
        terminal = json.loads((ROOT / "terminal.json").read_text())
        for slug, title in [("", "Gomnium · Projects and documentation"), ("plugins", "Plugins · Gomnium")]:
            directory = output / slug
            directory.mkdir(exist_ok=True)
            html = homepage.render(root=root, base_url=base_url,
                active=slug, canonical=base_url + (slug + "/" if slug else ""), title=title,
                milestones=roadmap, terminal=terminal)
            (directory / "index.html").write_text(html, encoding="utf-8")
        # Reuse the generated Zensical section indexes across the whole site.
        search = [["Gomnium", "", "Projects and documentation", "Organization"],
                  ["Plugins", "plugins/", "Monitor and extensions", "Organization"]]
        for project, name in PROJECT_SITES.items():
            slug = project.lower()
            for item in json.loads((output / slug / "search.json").read_text())["items"]:
                plain = unescape(re.sub(r"<[^>]*>", " ", item["text"]))
                search.append([unescape(item["title"]), slug + "/" + item["location"], plain, name])
        (output / "portal/search.json").write_text(json.dumps(search, ensure_ascii=False))
        error_page = templates.get_template("404.html").render(
            root=root, page_base=root, site_name="Gomnium", favicon="gomnium/assets/favicon.svg",
            guide_url="./#projects", guide_label="Browse projects",
        )
        (output / "404.html").write_text(error_page, encoding="utf-8")
        configs = [temp / project / "zensical.toml" for project in PROJECT_SITES]
        subprocess.run([sys.executable, ROOT / "tests/check_404.py", output, root, *configs], check=True)
        shutil.rmtree(ROOT / "site", ignore_errors=True)
        shutil.copytree(output, ROOT / "site")


if __name__ == "__main__":
    main()
