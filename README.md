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

The data are records of species in 10 km squares. Squares differ enormously in how well they have been searched, and the
observers have changed over the years, so raw dots show observers as much as species.

1. **Effort.** The number of species recorded in a square tells how well it has been searched. Butterfly watchers and
   moth trappers cover different squares, so species of similar families count more.
2. **All species together.** Each map is a mix of some twenty smooth patterns that all species share, and its change since 1991 a
   mix of eight more. What differs from square to square in ways that species do not is put down to the observers.
3. **Monitoring schemes.** Traps and transects with a known effort tell change in nature from change in observers.
4. **Prediction.** The map is drawn as if every square had been searched equally well in every period.
5. **Uncertainty.** Everything is fitted eight times with random weights for parts of the country. Change that is not clear is
   drawn pale.

The shading is therefore the probability of being recorded in a well-searched square, not abundance. The maps of the books use an
earlier model, one species at a time and without change.

[METHOD.md](METHOD.md) explains each step in full, with the formulas.
[reports/two-year-cycles.md](reports/two-year-cycles.md) tells which species are found more often every other year, some micros among them.

## Use

Needs [uv](https://docs.astral.sh/uv/).

The observations are not included. Those of Lepidoptera come from the Finnish Biodiversity Information Facility,
[laji.fi](https://laji.fi). With an access token (see `src/species_maps/laji.py`), download them and make the maps:

    LAJI_TOKEN=... uv run maps fetch 1990 2026
    uv run maps site

The second command makes the web site into `output/web/`: maps of all species, their change since the 1990s, search, and names in
Finnish, Swedish and English. It takes some twelve minutes on a laptop with a graphics processor that PyTorch can use. The site is
static files only and can be served from anywhere; `uv run maps publish` puts it on GitHub Pages:
<https://euxoa.github.io/species-maps/>. `uv run maps atlas` draws a PDF of the maps of change.

The map sets of the books are defined in `projects/`. They use older data that are not available for download.

## Licence

The code is under the MIT licence. The outline of Finland, `static/border.parquet`, is derived from the
regional boundaries of Statistics Finland, 2026 (CC BY 4.0); see `static/make_border.py`. Species ids and
families in `static/taxa_lepidoptera.csv` are from laji.fi, and names in `static/names_lepidoptera.csv` from laji.fi
and Wikidata (CC0). Maps made from laji.fi data should credit the
[Finnish Biodiversity Information Facility](https://ror.org/01c0yey93) (CC BY 4.0) and say that the data has been
processed.
