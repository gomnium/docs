# Working on the documentation publisher

Start with the [repository guide](README.md) and [publisher maintenance notes](docs/internal/README.md). Edit product guides in the owning repository's `docs/public/`. This repository owns the shared theme, publishing pipeline and central contributor guide. Keep decision records, requirements and review history in the owning repository's `docs/internal/`.

Use Python 3.11 or later and install `requirements-docs.txt`. Run both commands from the repository root to build and check the Pages artifact.

```sh
python build.py --base-url http://localhost:8000/preview/
python -m unittest discover -s tests -p test_publication.py
```

Pass `--sources /path/to/checkouts` to test unmerged source changes. The contributor guide and imported READMEs should link back to their own edit locations.
