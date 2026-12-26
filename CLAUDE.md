# CLAUDE.md

Distribution maps of Finnish Lepidoptera and Trichoptera, corrected for observer effort. Made for books.
Claude owns this repo: code, docs, structure. Commit and push as needed. Keep docs current and short, remove
what is outdated, and do not let old versions of things pile up: git has them.

Docs are this file, README.md (for outsiders), METHOD.md (the method with formulas, for people who do not know the
statistics; keep it in step with the code) and IDEAS.md (what might be done next). Do not add more, except
`experiments/spacetime/DIARY.md`: every tuning of that model with its settings and numbers. Add to it whenever one is run.

## Layout

    projects/<name>.toml   one per map set: source, years, effort model, drawing; <name>.csv lists its species
                           (or species_list = "<other project>")
    src/species_maps/      sources (raw -> obs), effort, model (assembles data), engine (the fits), spline, draw,
                           heldout (test on left-out squares), laji (download), grid (squares, sea, border), cli,
                           names (common names), web (site export)
    web/                   the web page: HTML, CSS and JS without a build step; it draws the maps itself.
                           Edit texts here (app.js), not in output/web, which is overwritten
    static/                small inputs in git: squares, coastal squares, border, taxa, names
    data/raw, obs, runs    gitignored: source files, cleaned observations, model input and output per project
    output/<project>/      gitignored: maps; output/web/ is the finished site
    archive/               gitignored: everything from before the 2026 rewrite

**`data/raw` and `archive/` are not in git and are partly the only copies. Never delete from them without asking.**

## Commands

    uv run maps all lepidoptera-2024     # fit and draw; or the steps `fit`, `draw`
    uv run maps test lepidoptera-2024    # log loss on left-out squares; needs a fitted project
    uv run maps ingest                   # rebuild data/obs after changing sources.py
    # the site: from the fits of experiments/spacetime (final.py ... boot), in that folder
    uv run --with torch python extra.py && uv run python now.py  # two-year species, maps -> data/runs/spacetime_now.npz
    uv run maps web                      # -> output/web, or --out FOLDER to try; server "web" in .claude/launch.json
    uv run maps publish                  # push output/web to the branch gh-pages: https://euxoa.github.io/species-maps/
    LAJI_TOKEN=... uv run maps names     # update static/names_lepidoptera.csv
    LAJI_TOKEN=... uv run maps fetch 1990 2026
    uv run pytest && uv run ruff check && uv run ruff format

Fitting and drawing takes about a minute on 8 cores.

## Design

- Steps talk through parquet files in `data/runs/<project>/`. A new model engine (GP, JAX, ...) reads `train` and
  `grid`, writes `fields` and `fits`, and gets drawing and comparison for free.
- Try new ideas in `experiments/<idea>/`, reading from `data/`. When one works, move it into the package and delete
  the experiment; when it does not, write the lesson into IDEAS.md and delete it.
- Maps need not reproduce to the digit, but changes to the method should be compared with previous `fields` and with
  `maps test`. That does not test the expected effort: for it, compare with the best-searched squares (METHOD.md, 10).

## Facts that are easy to get wrong

- Squares are YKJ (EPSG:2393) 10 km, named by the south-west corner: (n, e) = (667, 333).
- `laji_2023.parquet` was downloaded in August 2023, except 68 southern squares in February 2024. The year 2023 is
  therefore incomplete in most of the country: leave it out of anything about time.
- Match laji.fi species by id (MX...), never by name: about 30 species have been renamed since 2023.
- The download of 2026-12-24 (1990 to 2026, `obs = "laji_latest"`) has over 99% of the
  2023 download's species-squares per year until 2010, but only 94 to 97% for 2018 to 2023. laji.fi itself has changed:
  a few squares (665:330, 666:315, 679:344) have lost most of their records of those years and others have gained.
  Species keep nearly all their squares over 2000 to 2022.
- `lepidoptera-2026` is the 2024 list on that download, years 2000 to 2026. Against `lepidoptera-2024` the fields
  correlate 0.992 (median). The data changes at laji.fi alone do little (0.998); the three new years raise spreading
  species most (Araschnia levana, Limenitis populi, L. camilla, Apatura). Species with some ten squares or fewer are
  unstable: their maps can change a lot with one new square.
- `data/raw/monitoring` has the schemes Nocturna, NAFI and Syke's butterfly transects by place
  (`experiments/spacetime/monitoring.py`). Their records are also in the ordinary download. Nocturna has almost nothing for 2020 to 2024 there.
- laji.fi gives no 10 km square to an area that crosses the border of one, however small: 421,000 records of 1991 to 2026, 0.4% in the
  1990s and some 8% since 2020. `maps fetch` gets them apart (`data/raw/border_<date>`, by bounding box) and
  `sources.border` puts the 300,000 small ones in the square with most of them. The published maps of December 2026 lack them.
  A row whose first `aggregateBy` field is empty is left out by the service without a word.
- The taxon part of the laji.fi API needs the header `API-Version: 1`; without it the token is refused (401).
- laji.fi has no English species names for the 2024 list and lacks about 110 Swedish ones; Wikidata fills most.
- 11 species of the 2024 list have no records in the 2023 download, 7 of them still none in the 2026 one.
- `macrolepidoptera-2026` has all other macros, also those with one record: Noctuidae, Geometridae, the 46 Erebidae that
  used to be noctuids (Catocala, Hypena, Herminia...), and Hepialidae, Cossidae, Zygaenidae, Sesiidae, Limacodidae and
  Uraniidae. Psychidae are left out. The group "owlets" on the page is Noctuidae with those Erebidae.
- Two-year species there are those of `macrolepidoptera-2014` (Xestia fennica is now X. rhaetica, Elophos vittaria is
  Yezognophos vittaria), and Lasionycta skraelingia and Polia lamuta, which are clear in the data.
- `microlepidoptera-2026` has the 513 Tortricidae, Crambidae and Pyralidae with 10 squares or more. On left-out squares
  93% of the maps beat a model with effort only. In the best-searched squares they agree with what was found about as
  well as `lepidoptera-2026` does, but north of 7200 only 53 squares have 20 tortricids or more, and 14 have 20
  pyraloids. Priors barely depend on the species chosen: with 150 of them the maps were the same (correlation 0.999).
- The browser computes the maps of the site from patterns and loadings (`web.pack`); `fade` is both in web.py and app.js.
- Groups on the page (`GROUPS` in web.py) are families or lists (projects) and may overlap; their names are in web/app.js.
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
