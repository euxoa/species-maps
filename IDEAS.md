# Ideas

Not plans. The old scripts mentioned here are not in this repo (see CLAUDE.md, History).

**Maps of change.** Show spread or retreat over years or decades, with arrows or colour. Effort changes over
time as well as place; one way out is to agree that some species have been stable and calibrate with them. The
laji.fi data have the years. An early version without space: yearly trends per species with log(species count) as
effort, in Stan (`spec_change3.stan`, `spec_change.R`). A second effort proxy is worth having here, since a
species count saturates.

**Non-stationary smoothness.** A spline assumes the same smoothness everywhere, but ranges have sharp edges in some
places and not in others. Options: kernels learnt from a matrix or tensor decomposition of all species, or
smoothing in the space of climate and vegetation instead of the map. An LDA of species by square with 20 to 50
components was tried (`tensors.R`), next in line was logistic PCA. Low-rank factors shared by all species would
also help the rare ones, whose own data cannot support a map.

**Effort coefficient of rare species.** *k* is estimated for each species alone. It is about 1 to 3 for most, but runs
off for some with around ten observations or fewer (168 for Pyrgus andromedae). A prior shared by all species
would settle it, and is the most obvious gain from a Bayesian model.

**Other engines.** Approximate GPs. INLA worked in 2015 (`trichomaps.R`, end); a full GP in Stan was too slow
(`gp.stan`). Any engine can be compared with mgcv on held-out squares, using the same `train` and `grid` files.

**Migration forecasts.** Predict migrant observations from 850 hPa theta-e and low-level winds over an area reaching
to the south-east of Finland. Needs daily records, so another download than the one here.

**Maps as objects.** A field is 3 800 numbers, plus a few dots and a shared outline: far smaller than an image. A
browser could draw them, with all species in one file. `fields.parquet` is already close to that.
