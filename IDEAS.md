# Ideas

Not plans. The old scripts mentioned here are not in this repo (see CLAUDE.md, History).

**Maps of change.** Show spread or retreat over years or decades, with arrows or colour. Effort changes over
time as well as place; one way out is to agree that some species have been stable and calibrate with them. The
laji.fi data have the years. An early version without space: yearly trends per species with log(species count) as
effort, in Stan (`spec_change3.stan`, `spec_change.R`). A second effort proxy is worth having here, since a
species count saturates. With a trend *b* that is linear on the logit scale, an error in what is called stable shifts
each species by its own *k* times the same amount, so compare *b*/*k*, and only within one kind of effort. A constant
*b* on a sloping surface is a front moving at speed *b* / |slope|, which gives the arrows.

**Shared priors and a curved effort term.** Work, in `experiments/priors/`, not yet in the package. The spread of
the smoothness and of the effort coefficients over all species is learnt first and then used as a prior for each
(empirical Bayes), so maps are still fitted one by one, and all of them take under a minute. Tested on
`lepidoptera-2026` by leaving out blocks of 50 x 50 km, five folds, log loss:
- The new model is better for 93% of the species. The loss falls by 22% for species with at most 15 squares (11%
  if *p* is kept within 0.001 to 0.999, so half of it is about fewer confident mistakes), 6% for 16 to 50 and 2 to 3%
  for the common ones.
- For the common ones nearly all of this comes from the *shape* of the effort term. *k* log *E* is too simple: the
  odds grow slowly at first and steeply in well-searched squares. A natural cubic spline of log *E* with three
  coefficients does better than log(*E* + *c*) or a square.
- For the rare ones it comes from the prior on smoothness, and then from the one on effort. A prior on *k*
  alone did little, since the surface runs away as well: seven squares, 15 degrees of freedom and a perfect fit.
- The species' own record must be left out of its effort, or the test is not fair.
- Averaging over smoothness is a little better than taking the best value. Averaging over the coefficients with a
  normal approximation is much worse, as it lifts the areas with only zeros.
- The rarest get soft blobs instead of black patches. Common species get a little darker in the south and paler in
  the north, but that hangs on the next item.

**Expected effort.** The effort that maps are drawn for (METHOD.md, section 6) is too low in the north, in the current
maps too. It is the slope of *average* squares, and average squares are searched less in the north, so lack of
searching is taken for lack of species. In northern Lapland the five best squares have 3 to 6 times the expected
count, in the far south 1.2 to 1.7 times. A better estimate (`experiments/priors/effort_top.py`): the full species
number by Chao2, from species seen in one or two years only, in squares with a nearly complete list, and a quadratic
surface through these. Few such squares are in the north (north of 7200, about 28 for night-flying families, 49 for
the easy ones, 6 for the difficult).
- In the ten best-searched squares of each 200 km zone, species with over 100 squares were found in 47, 22 and 16% of
  cases from 7200 northwards. The current maps say 23, 12 and 5%, the new model with the Chao effort 38, 24 and 15%
  (`reality.py`). Further south the best squares are above the Chao level, and all versions stay below what was found.
- Maps change a lot: in species with over 500 squares, *p* rises by 0.2 on average from 7000 to 7600.
- Quantile regression of the counts is still too low in the north, record numbers as effort give far too much.
- Completeness (count / full count) in place of the count as the effort term: no better on held-out squares.

**Non-stationary smoothness.** A spline assumes the same smoothness everywhere, but ranges have sharp edges in some
places and not in others. Options: kernels learnt from a matrix or tensor decomposition of all species, or
smoothing in the space of climate and vegetation instead of the map. An LDA of species by square with 20 to 50
components was tried (`tensors.R`). Tried on top of the shared priors: the main patterns (5 or 12) of the fitted
surfaces as extra terms with a learnt prior. No gain with 5, worse with 12 (`:f5` in `experiments/priors/cv.py`).
Those patterns come from surfaces that are already smooth, so they cannot bring sharp edges; a decomposition of the
records themselves, or environmental data, might.

**Other engines.** Approximate GPs. INLA worked in 2015 (`trichomaps.R`, end); a full GP in Stan was too slow
(`gp.stan`). Any engine can be compared with mgcv on held-out squares
(`experiments/priors/folds.py` and `score.py`).

**Migration forecasts.** Predict migrant observations from 850 hPa theta-e and low-level winds over an area reaching
to the south-east of Finland. Needs daily records, so another download than the one here.

**Maps as objects.** A field is 3 800 numbers, plus a few dots and a shared outline: far smaller than an image. A
browser could draw them, with all species in one file. `fields.parquet` is already close to that.
