# Gomnium documentation

[Open the documentation](https://gomnium.github.io/Docs/) · [Contributor development setup](sites/gomnium/docs/contributing/development-setup.md)

The guides and module READMEs live with their projects. This repository owns the Zensical configuration, templates, landing-page artwork, build, and GitHub Pages deployment. Skeleton's login artwork is shared with its landing page and is imported from Skeleton's `frontend/assets/desk/`.

## Build locally

Use Python 3.11 or later and Git.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-docs.txt
python build.py --base-url http://localhost:8000/
python -m http.server 8000 --directory site
```

Open http://localhost:8000/. The build fetches the public default branches of Gomnium, Gomlin, Skeleton, Vue and plugin-monitor. For local changes, pass `--sources /path/to/checkouts` with sibling checkouts using lowercase folder names or their GitHub repository names.

The Documentation workflow deploys on changes to this repository, refreshes project content hourly and accepts manual runs. Pull requests build and validate the site.

The organization homepage lists project documentation followed by the milestones in [roadmap.json](roadmap.json). Add a title, description and either a label such as `Proposed` or an ISO date such as `2027-01-15`. Dated milestones appear first, in chronological order. Set `done` to true to hide it.

## Site layout

| Change | Source |
| --- | --- |
| Navigation and controls | `shared/overrides/partials/site-header.html` |
| Landing hero and documentation links | `shared/overrides/partials/hero.html` and `topics.html` |
| Palettes, typography, artwork placement and responsive layouts | `sites/portal/site.css` |
| Theme switching, navigation, search and interactive artwork | `sites/portal/site.js` |
| Organization and Plugins copy | `sites/index.html` |
| Framework, Skeleton and Gomlin copy | Project settings and landing front matter in `sites/<project>/` |
| Organization milestones | `roadmap.json` |
