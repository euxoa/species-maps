# Species maps

Distribution maps of Finnish moths, butterflies and caddisflies, estimated from opportunistic
observations and corrected for where people look. The maps have been made for books; this is the code.

## Method

The data are records of species in 10 km squares. Squares differ enormously in how well they
have been searched, so raw dots show observers as much as species.

1. **Effort.** The number of species recorded in a square measures how well it is known. With all
   Lepidoptera, the families are first divided softly into three components with a topic model (LDA),
   roughly night-flying, easy or day-flying, and difficult. The effort behind a species is a count of species
   weighted by how similar their families are to its own.
2. **Occurrence.** For each species, a logistic model fitted with [mgcv](https://cran.r-project.org/package=mgcv):

       logit P(recorded in square) = s(east, north) + k log(effort)

   where *s* is a thin plate spline and *k* is estimated for each species.
3. **Prediction** is made as if every square were well searched. Species richness itself falls towards the
   north, so "well searched" is a trend surface of species number, scaled to the best known square.
4. **Drawing.** Shading shows the estimated probability. Dots are observations where the model did not expect
   them. Species found in fewer than four squares are drawn as dots only. For caddisflies, squares at
   open sea are faded out.

The shading is therefore the probability of being recorded in a well-searched square, not abundance.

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
