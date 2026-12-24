# Species maps

Distribution maps of Finnish moths, butterflies and caddisflies, estimated from opportunistic
observations and corrected for where people look. The maps have been made for books; this is the code.

## Method

The data are records of species in 10 km squares. Squares differ enormously in how well they
have been searched, so raw dots show observers as much as species.

1. **Effort.** The number of species recorded in a square tells how well it has been searched. Butterfly watchers and
   moth trappers cover different squares, so with all Lepidoptera, species of similar families count more.
2. **Occurrence.** For each species, a statistical model estimates how the chance of being recorded depends on place,
   as a smooth surface over the map, and on effort.
3. **Prediction.** The map is drawn as if every square had been searched well.
4. **Drawing.** Shading shows the estimated probability. Dots are observations where the model did not expect
   them, or all observations if there are too few for a model.

The shading is therefore the probability of being recorded in a well-searched square, not abundance.

[METHOD.md](METHOD.md) explains each step in full, with the formulas.

## Use

Needs [uv](https://docs.astral.sh/uv/), and R with the packages `mgcv` and `arrow`.

The observations are not included. Those of Lepidoptera come from the Finnish Biodiversity Information Facility,
[laji.fi](https://laji.fi). With an access token (see `src/species_maps/laji.py`), download them and make the maps:

    LAJI_TOKEN=... uv run maps fetch 2000 2026
    uv run maps all lepidoptera-2026

Map sets are defined in `projects/`. The others there use older data that are not available for download.

## Licence

The code is under the MIT licence. The outline of Finland, `static/border.parquet`, is derived from the
regional boundaries of Statistics Finland, 2026 (CC BY 4.0); see `static/make_border.py`. Species ids and
families in `static/taxa_lepidoptera.csv` are from laji.fi.
