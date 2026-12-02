# Maintaining the documentation publisher

The hourly Pages build reads each product's default branch. For a documentation migration, merge the publisher's compatibility changes first, then merge each product independently. The build takes guides and their assets from `docs/public/` when that directory exists. A repository on its previous layout supplies only the specific guides and assets listed in `LEGACY_GUIDES` in `build.py`.

The source directory determines each generated page's GitHub edit link. Central pages and imported READMEs carry their own edit targets. A link from a legacy Gomlin guide to a decision opens the record on GitHub at the source revision used for that build. Old website decision URLs open the corresponding public architecture, provider or workflow guide through the organization 404 page.

To publish a Framework module, link its source-adjacent README from the Framework public module index. After all migrated repositories reach their default branches, remove the legacy allowlist, legacy provider supplement and old-layout link handling together.

Run the build and `python -m unittest discover -s tests -p test_publication.py` when changing the boundary. The fixture checks that internal documents and assets stay out of rendered HTML, search data and sitemaps.
