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

from mcp_catalog import project_info, write_mcp_catalog
from roadmap import read_milestones

ROOT = Path(__file__).resolve().parent
PROJECT_SITES = {"Gomnium": "Framework", "Gomlin": "Gomlin", "Skeleton": "Skeleton"}
README_PROJECTS = ("Vue", "plugin-monitor")

# Exact inputs from repositories that still use the original docs directory.
LEGACY_GUIDES = {
    "Gomnium": ("agents.md", "getting-started.md", "modules.md"),
    "Gomlin": (
        "architecture.md", "getting-started.md", "guide.md", "development/testing.md",
        "features/acp.md", "features/issues.md", "features/providers.md", "features/tui.md",
        "features/workers.md", "features/images/live-context-meter.png",
        "reference/api.md", "reference/configuration.md", "reference/index.md",
    ),
    "Skeleton": ("architecture.md", "getting-started.md", "development/documentation.md"),
}
# The original Framework module index did not link these published providers.
LEGACY_PROVIDERS = (
    "auth/github", "auth/ldap", "auth/local", "auth/middleware/rbac", "auth/oidc",
    "auth/rbac/store/orm", "locale/store/orm", "mailer/queue/orm", "mailer/smtp",
)
MODULE_README = re.compile(
    r"(?<=\()https://github\.com/gomnium/gomnium/blob/main/([a-z0-9_/-]+/README\.md)(?=\))",
    re.IGNORECASE,
)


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

    readme = source.resolve() / path
    if readme.resolve() != readme:
        raise ValueError(f"Expected a regular README at {readme}")
    body = readme.read_text()
    output.parent.mkdir(parents=True, exist_ok=True)
    edit = f"https://github.com/gomnium/{repo}/edit/main/{path}"
    output.write_text(f"---\nsource_edit: {edit}\n---\n\n" + re.sub(r"\]\(([^\s()]+)\)", link, body))


def checkout(sources, name):
    if name == "plugin-monitor" and (sources / "plugin-administration").is_dir():
        return sources / "plugin-administration"
    local = sources / name.lower()
    return local if local.is_dir() else sources / name


def copy_public_tree(source, destination):
    """Stage publishable files without following links into sibling source trees."""
    def exclude(directory, entries):
        return [entry for entry in entries if entry == "internal" or (Path(directory) / entry).is_symlink()]

    shutil.copytree(source, destination, dirs_exist_ok=True, ignore=exclude)


def stage_public_docs(name, source, docs, sha):
    source_docs = source.resolve() / "docs"
    public = source_docs / "public"
    if source_docs.is_symlink() or public.is_symlink():
        raise ValueError(f"Expected a public documentation directory in {source}")
    if public.is_dir():
        copy_public_tree(public, docs)
        return "docs/public"

    for filename in LEGACY_GUIDES[name]:
        path = source_docs / filename
        if path.resolve() != path:
            raise ValueError(f"Invalid public guide: {path}")
        target = docs / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        if name == "Gomlin" and path.suffix == ".md":
            # Historical guides link to decision records that now live only on GitHub.
            decisions = f"https://github.com/gomnium/gomlin/blob/{sha}/docs/decisions/"
            body = re.sub(r"(?<=\]\()(?:\.\./)*decisions/", decisions, path.read_text())
            target.write_text(body, encoding="utf-8")
        else:
            shutil.copyfile(path, target)
    return "docs"


def framework_references(sources, docs, source_dir):
    framework = checkout(sources, "Gomnium")
    reference = docs / "modules.md"
    index = reference.read_text()
    files = set(MODULE_README.findall(index))
    if source_dir == "docs":
        files.update(f"{directory}/README.md" for directory in LEGACY_PROVIDERS)
    for file in sorted(files):
        path = Path(file)
        if path.is_absolute() or "internal" in path.parts or path.parts[0] == "docs":
            raise ValueError(f"Invalid public module README: {file}")
        target = Path("reference") / path.parent / "index.md"
        import_readme(framework, path, docs / target, "Gomnium")
    reference.write_text(MODULE_README.sub(lambda match: f"reference/{Path(match[1]).parent}/index.md", index))
    for repo in README_PROJECTS:
        import_readme(checkout(sources, repo), Path("README.md"), docs / (repo.lower() + ".md"), repo)


def merge_settings(defaults, overrides):
    """Merge nested TOML tables. Project lists and scalar values replace defaults."""
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(defaults.get(key), dict):
            merge_settings(defaults[key], value)
        else:
            defaults[key] = value


def write_project_config(config, slug, base_url, sha, version, source_dir):
    settings = tomllib.loads((ROOT / "shared/zensical.toml").read_text())
    project = settings["project"]
    overrides = tomllib.loads(config.read_text())
    merge_settings(project, overrides["project"])
    for palette in project["theme"]["palette"]:
        if "scheme" in palette:
            palette.update(overrides.get("palette_colors", {}))
    project["edit_uri"] = f"edit/main/{source_dir}/"
    project["site_url"] = base_url + slug + "/"
    project["repo_url"] = f"https://github.com/gomnium/{slug}"
    project["extra"].update(
        org_root=urlsplit(base_url).path or "/",
        project_slug=slug,
        build={"version": version, "sha": sha, "short_sha": sha[:8]},
    )
    config.write_text(tomli_w.dumps(settings), encoding="utf-8")


def build_project(name, sources, stage, base_url, source_info):
    slug = name.lower()
    source = checkout(sources, name)
    docs = stage / "docs"
    sha = source_info["commit"]
    source_dir = stage_public_docs(name, source, docs, sha)
    shutil.copytree(ROOT / "shared/assets", docs / "assets", dirs_exist_ok=True)
    overlay = ROOT / "sites" / slug
    copy_public_tree(overlay / "docs", docs)
    shutil.copyfile(overlay / "zensical.toml", stage / "zensical.toml")
    shutil.copytree(ROOT / "shared/overrides", stage / "overrides", dirs_exist_ok=True)
    if name == "Gomnium":
        copy_public_tree(ROOT / "docs/public", docs)
        framework_references(sources, docs, source_dir)
        if urlsplit(base_url).hostname in {"localhost", "127.0.0.1", "::1"}:
            guide = docs / "docs-mcp.md"
            guide.write_text(guide.read_text().replace("https://mcp.gomnium.dev/mcp", "http://127.0.0.1:8792/mcp"))
            summary = source / "internal/reports/coverage/public-summary.json"
            if summary.is_file() and summary.resolve() == source.resolve() / "internal/reports/coverage/public-summary.json":
                fields = ("percentage", "testsPassed", "coveredStatements", "linesInCoveredBlocks", "filesExercised")
                metrics = json.loads(summary.read_text())
                public_metrics = {key: metrics[key] for key in fields}
                (docs / "assets/local-coverage.json").write_text(json.dumps(public_metrics))
    run = int(os.environ.get("GITHUB_RUN_ID", "0"))
    version = source_info["revision"]
    write_project_config(stage / "zensical.toml", slug, base_url, sha, version, source_dir)
    subprocess.run([sys.executable, "-m", "zensical", "build", "--clean", "--strict"], cwd=stage, check=True)
    (stage / "site/version.json").write_text(json.dumps(dict(project=slug, tag=version, commit=sha, pipeline=run)))
    if name == "Gomlin":
        subprocess.run([sys.executable, "-m", "unittest", "test_gomlin"], cwd=stage, check=True,
                       env={**os.environ, "PYTHONPATH": os.pathsep.join(map(str, (ROOT, ROOT / "tests")))})
    return stage / "site"


def write_search_index(output, projects):
    # Reuse the generated Zensical section indexes across the whole site.
    search = [["Gomnium", "", "Projects and documentation", "Organization"],
              ["Plugins", "plugins/", "Monitor and extensions", "Organization"]]
    for project, name in projects.items():
        slug = project.lower()
        for item in json.loads((output / slug / "search.json").read_text())["items"]:
            plain = unescape(re.sub(r"<[^>]*>", " ", item["text"]))
            search.append([unescape(item["title"]), slug + "/" + item["location"], plain, name])
    (output / "portal/search.json").write_text(json.dumps(search, ensure_ascii=False))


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
        metadata = {}
        for name in (*PROJECT_SITES, *README_PROJECTS):
            slug = "plugin-administration" if name == "plugin-monitor" else name.lower()
            key = "framework" if name == "Gomnium" else slug
            metadata[key] = project_info(checkout(sources, name), slug)
        metadata["docs"] = project_info(ROOT, "docs")
        output = temp / "public"
        output.mkdir()
        for project in PROJECT_SITES:
            key = "framework" if project == "Gomnium" else project.lower()
            site = build_project(project, sources, temp / project, base_url, metadata[key])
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
        write_search_index(output, PROJECT_SITES)
        write_mcp_catalog(output, ROOT, [name.lower() for name in PROJECT_SITES], metadata)
        error_page = templates.get_template("404.html").render(
            root=root, page_base=root, site_name="Gomnium", favicon="gomnium/assets/favicon.svg",
            guide_url="./#projects", guide_label="Browse projects",
        )
        (output / "404.html").write_text(error_page, encoding="utf-8")
        configs = [temp / project / "zensical.toml" for project in PROJECT_SITES]
        subprocess.run([sys.executable, ROOT / "tests/check_404.py", output, root, *configs], check=True)
        shutil.rmtree(ROOT / "site", ignore_errors=True)
        # Make the single MCP snapshot visible only after its complete copy.
        # The staging directory can be on a different filesystem from site/.
        shutil.copytree(output, ROOT / "site", ignore=lambda folder, names: ["mcp.json"] if Path(folder) == output / "portal" else [])
        destination = ROOT / "site/portal/mcp.json"
        temporary = destination.with_suffix(".tmp")
        shutil.copyfile(output / "portal/mcp.json", temporary)
        temporary.replace(destination)


if __name__ == "__main__":
    main()
