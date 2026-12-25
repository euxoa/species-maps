# Species maps

Distribution maps of Finnish moths, butterflies and caddisflies, estimated from opportunistic
observations and corrected for where people look. The maps have been made for books, listed below; this is the code.

## Books

The maps were made for these books. The method has been improved since, so maps made now differ from the printed ones,
most in the north. The git tag `as-printed` has the code whose maps are very close to the printed ones.

- Kimmo Silvonen, Morten Top-Jensen and Michael Fibiger: *Suomen päivä- ja yöperhoset: maastokäsikirja* (A field guide
  to the butterflies and moths of Finland). Bugbook Publishing, 2014. Map set `macrolepidoptera-2014`.
- Juha Salokannel and Keijo Mattila: *Suomen vesiperhoset* (Trichoptera of Finland). Tibiale, 2018. Map set
  `trichoptera-2017`.
- Kimmo Silvonen, Kari Kulmala, Peter Waselius and Jorma Silvonen: *Suomen perhoset ja toukat, osa 1* (Finnish
  butterflies and moths and their caterpillars, part 1). Tibiale, 2024. Map set `lepidoptera-2024`. It was to be the
  first of a series, but remains the only part: Kimmo Silvonen died in 2023.

## Method

The data are records of species in 10 km squares. Squares differ enormously in how well they
have been searched, so raw dots show observers as much as species.

1. **Effort.** The number of species recorded in a square tells how well it has been searched. Butterfly watchers and
   moth trappers cover different squares, so with all Lepidoptera, species of similar families count more.
2. **Occurrence.** For each species, a statistical model estimates how the chance of being recorded depends on place,
   as a smooth surface over the map, and on effort. What is usual for all species helps with the rare ones.
3. **Prediction.** The map is drawn as if every square had been searched well. How many species that means in each part
   of the country is learnt from squares where the search has been nearly complete.
4. **Drawing.** Shading shows the estimated probability. Dots are observations where the model did not expect
   them, or all observations if there are too few for a model.

The shading is therefore the probability of being recorded in a well-searched square, not abundance.

[METHOD.md](METHOD.md) explains each step in full, with the formulas.

## Use

Needs [uv](https://docs.astral.sh/uv/).

The observations are not included. Those of Lepidoptera come from the Finnish Biodiversity Information Facility,
[laji.fi](https://laji.fi). With an access token (see `src/species_maps/laji.py`), download them and make the maps:

    LAJI_TOKEN=... uv run maps fetch 2000 2026
    uv run maps all lepidoptera-2026

A web site of a map set, with search and names in Finnish, Swedish and English, is made with
`uv run maps web lepidoptera-2026 macrolepidoptera-2026 microlepidoptera-2026` into `output/web/`. It is static files only and can be served from anywhere;
`uv run maps publish` puts it on GitHub Pages: <https://euxoa.github.io/species-maps/>.

Map sets are defined in `projects/`. The others there use older data that are not available for download.

## Licence

The code is under the MIT licence. The outline of Finland, `static/border.parquet`, is derived from the
regional boundaries of Statistics Finland, 2026 (CC BY 4.0); see `static/make_border.py`. Species ids and
families in `static/taxa_lepidoptera.csv` are from laji.fi, and names in `static/names_lepidoptera.csv` from laji.fi
and Wikidata (CC0). Maps made from laji.fi data should credit the
[Finnish Biodiversity Information Facility](https://ror.org/01c0yey93) (CC BY 4.0) and say that the data has been
processed.
