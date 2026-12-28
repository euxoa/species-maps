# CLAUDE.md

Distribution maps of Finnish Lepidoptera and Trichoptera, corrected for observer effort. Made for books.
Claude owns this repo: code, docs, structure. Commit and push as needed. Keep docs current and short, remove
what is outdated, and do not let old versions of things pile up: git has them.

Docs are this file, README.md (for outsiders), METHOD.md (the method with formulas, for people who do not know the
statistics; keep it in step with the code) and IDEAS.md (what might be done next). Do not add more, except
`experiments/spacetime/DIARY.md`: every tuning of that model with its settings and numbers. Add to it whenever one is run. `reports/`
holds findings about the species themselves: `two-year-cycles.md`.

Two models live here. `spacetime/` makes the web site and the atlas of change: all species together, 1991 to 2026. The older
one (engine, spline, model) makes the map sets of the books, one species at a time and without change.

## Layout

    src/species_maps/      sources (raw -> obs), laji (download), effort, grid (squares, sea, border), names, web (site), cli
      spacetime/           the model of the site; the order of the steps is in its __init__.py. species.toml: what experts know
      engine, spline, model, heldout, draw, project    the maps of the books; engine.effort_curve and draw.dots are used by both
    projects/<name>.toml   one per map set of the books: source, years, effort model, drawing; <name>.csv lists its species
    web/                   the web page: HTML, CSS and JS without a build step; it draws the maps itself.
                           Edit texts here (app.js), not in output/web, which is overwritten
    experiments/spacetime/ checks of the site's model on hidden data, and its diary
    experiments/cycles/    which species have a two-year cycle, and where (reports/two-year-cycles.md)
    static/                small inputs in git: squares, coastal squares, border, taxa, names, species of the site
    data/raw, obs, runs    gitignored: source files, cleaned observations, fits (runs/spacetime, runs/<project>)
    output/                gitignored: web/ is the finished site, change/ the atlas, <project>/ the maps of the books
    archive/               gitignored: everything from before the 2026 rewrite

**`data/raw` and `archive/` are not in git and are partly the only copies. Never delete from them without asking.**

## Commands

    LAJI_TOKEN=... uv run maps fetch 1990 2026   # records, those on borders of squares, monitoring schemes
    uv run maps site                     # all from the download to the site: ingest laji_latest, model, web (12 min)
    uv run maps model                    # eight fits, added species, maps -> data/runs/spacetime
    uv run maps web                      # -> output/web, or --out FOLDER to try; server "web" in .claude/launch.json
    uv run maps atlas                    # output/change/atlas.pdf; change.csv is there from `model`
    uv run maps publish                  # push output/web to the branch gh-pages: https://euxoa.github.io/species-maps/
    LAJI_TOKEN=... uv run maps names     # update static/names_lepidoptera.csv
    uv run maps all lepidoptera-2024     # maps of a book, fit and draw; or the steps `fit`, `draw`. A minute
    uv run maps test lepidoptera-2024    # log loss on left-out squares; needs a fitted project
    uv run maps ingest                   # rebuild data/obs of the books after changing sources.py
    uv run python experiments/spacetime/check_groups.py 4   # and the other checks there, after changing the model
    uv run pytest && uv run ruff check && uv run ruff format

Ask before `publish`.

## Design

- Steps talk through files in `data/runs/`: spacetime/ has shares, lists, fit_<seed>.npz, added_<seed>.npz and maps.npz.
- The model of the site runs on the graphics processor through torch (MPS, CUDA, else a slow CPU).
- Try new ideas in `experiments/<idea>/`, reading from `data/`. When one works, move it into the package and delete
  the experiment; when it does not, write the lesson into IDEAS.md and delete it.
- Maps need not reproduce to the digit, but changes to the method should be compared with the previous maps and tested on hidden
  data. That does not test the level of the maps: for it, compare with the best-searched squares (METHOD.md, 13).

## Facts that are easy to get wrong

- Squares are YKJ (EPSG:2393) 10 km, named by the south-west corner: (n, e) = (667, 333).
- `laji_2023.parquet` was downloaded in August 2023, except 68 southern squares in February 2024. The year 2023 is
  therefore incomplete in most of the country: leave it out of anything about time.
- Match laji.fi species by id (MX...), never by name: about 30 species have been renamed since 2023.
- The download of 2026-12-24 (1990 to 2026, `obs = "laji_latest"`) has over 99% of the
  2023 download's species-squares per year until 2010, but only 94 to 97% for 2018 to 2023. laji.fi itself has changed:
  a few squares (665:330, 666:315, 679:344) have lost most of their records of those years and others have gained.
  Species keep nearly all their squares over 2000 to 2022.
- Species with some ten squares or fewer are unstable: their maps can change a lot with one new square.
- `data/raw/monitoring` has the schemes Nocturna, NAFI and Syke's butterfly transects by place
  (`spacetime/monitoring.py`). Their records are also in the ordinary download. Nocturna has almost nothing for 2020 to 2024 there.
- laji.fi gives no 10 km square to an area that crosses the border of one, however small: 421,000 records of 1991 to 2026, 0.4% in the
  1990s and some 8% since 2020. `maps fetch` gets them apart (`data/raw/border_<date>`, by bounding box) and
  `sources.border` puts the 300,000 small ones in the square with most of them.
  A row whose first `aggregateBy` field is empty is left out by the service without a word.
- The taxon part of the laji.fi API needs the header `API-Version: 1`; without it the token is refused (401).
- laji.fi has no English species names for the 2024 list and lacks about 110 Swedish ones; Wikidata fills most.
- 11 species of the 2024 list have no records in the 2023 download, 7 of them still none in the 2026 one.
- `static/site_species.csv`: species that are on the page however few their squares, with the list they came from ("easy" is the
  2024 book), whether they get maps of even and odd years, and the name in the book. Others need `FEW` squares (web.py).
  "macros" has the 46 Erebidae that used to be noctuids (Catocala, Hypena, Herminia...), and no Psychidae.
- Two-year species there are those with P over 0.8 in `experiments/cycles` (`reports/two-year-cycles.md`), not those of the books. *Erebia embla* (0.78)
  was added by hand, as it alternates in the neighbouring countries too.
  Two of them have no list: they are on the page for their number of squares.
- Species that no scheme covers (`COVERED` in schemes.py) have `assumed` in meta.json, and the page says so where change is shown.
- The foot of the page has the day and the commit of the build: commit and push first, then `maps web`, or it shows `+` and no link.
- The browser computes the maps of the site from patterns and loadings (`web.pack`); `fade` is both in change.py and app.js.
- Groups on the page (`GROUPS` in web.py) are families or lists and may overlap; their names are in web/app.js.
- Coenonympha arcania and Drymonia ruficornis were on the publisher's list but left out by hand in 2024.
- Suffix _0 is even years, _1 odd. In `archive/repo-2024/models2023` they are swapped; the PDFs in `maps2023` are right.
- Shades are on a fixed scale, p = 0 to 1. The old maps stretched the scale for each species, so some look darker.
- The mgcv model (tag `as-printed`) was replaced on 2026-12-25 by one with shared priors, an effort curve and a new
  expected effort. Fields correlate 0.92 to 0.97 (median, by project) with the earlier ones. Common Lepidoptera are
  darker from 7000 northwards, by 0.15 to 0.25 on average; caddisflies are a little paler everywhere.
- The mgcv model against the still older results: 2024 fields correlated 0.998 (median) and were up to 0.11 lower for
  some night-flying species, mainly from the different LDA implementation; the 2017 and 2014 maps looked the same.
- Even and odd year maps use the effort of all years, as in the old code.

## History

This repo is public, or meant to be: no tokens, no data, no private addresses in commits (the repo's git config uses
GitHub's no-reply address). The history before December 2026 must stay private, since it has things that may not be
published, among them a GADM outline. It is in `archive/git-2024` (`git --git-dir=archive/git-2024 log`; old scripts
under the tag `legacy-2024`) and in the private GitHub repo `species-maps-old`.
