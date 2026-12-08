# Gomnium documentation

[Open the documentation](https://www.gomnium.dev/) · [Contributor development setup](docs/public/contributing/development-setup.md)

The guides and module READMEs live with their projects. This repository owns the Zensical configuration, templates, landing-page artwork, build, and GitHub Pages deployment.



## What belongs on the site

| Source in the owning repository | Purpose |
| --- | --- |
| `docs/public/` | User and contributor guides, reference pages and their assets. The publisher places their contents at the existing project URLs. |
| `docs/internal/` | Maintainer and agent knowledge. Keep architectural decisions in `adr/`, business requirements in `brd/` and lasting review records in `reviews/`. These files stay on GitHub and the publisher skips them. |
| `AGENTS.md` | Repository-specific instructions for agents, with links to the relevant internal material. |
| Source-adjacent READMEs | Framework publishes the module and provider READMEs linked from its public module index. Vue and Monitor use their root README as the public reference. |

Add a directory when it has material. Keep public guides self-contained and use GitHub links when a reader needs the underlying record. Both public and internal source directories are readable in a public GitHub repository.

The central contributor guide under this repository's `docs/public/` appears in the Framework guide. A project's `sites/<project>/` overlay supplies its landing template data and artwork. See the [publisher maintenance notes](docs/internal/README.md) for staging and rollout details.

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

The organization homepage lists project documentation followed by the milestones in [roadmap.json](roadmap.json). Add a title, description and either a label such as `Proposed` or an ISO date such as `2027-01-15`. The first three dated milestones form the timeline. Later dates follow in chronological order, then proposals appear under their shared label. Set `done` to true to hide it.

## Site layout

| Change | Source |
| --- | --- |
| Shared Zensical settings and favicon | `shared/zensical.toml` and `shared/assets/` |
| Project navigation, theme overrides and landing copy | `sites/<project>/zensical.toml` |
| Project links in the header and on the homepage | `shared/overrides/partials/projects.html` |
| Navigation and controls | `shared/overrides/partials/site-header.html` |
| Landing hero and documentation links | `shared/overrides/partials/hero.html` and `topics.html` |
| Palettes, typography, artwork placement and responsive layouts | `sites/portal/site.css` |
| Theme switching, navigation, search and interactive artwork | `sites/portal/site.js` |
| Organization and Plugins copy | `sites/index.html` |
| Organization milestones | `roadmap.json` |

Select the illustrated computer on the organization homepage to open the terminal. Edit `terminal.json` to change the demo commands and sample responses. Both playback and typed commands use those entries. The demo runs in the browser and supports `help`, `clear`, and `replay`.

### Local editing preview

Run **Docs: Run local preview** in the Gomnium VS Code workspace or run
`bash preview.sh` from this repository. Open `http://localhost:8000/`.
The task installs the documented build dependencies in `.venv` if needed.
It builds from sibling checkouts and rebuilds when documentation sources change.
Refresh the browser after the rebuild. The publisher imports project guides
from their owning repositories.

