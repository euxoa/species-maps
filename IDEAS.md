# Ideas

Not plans. The old scripts mentioned here are not in this repo (see CLAUDE.md, History).

**Maps of change.** Show spread or retreat over years or decades, with arrows or colour. Effort changes over
time as well as place; one way out is to agree that some species have been stable and calibrate with them. The
laji.fi data have the years. An early version without space: yearly trends per species with log(species count) as
effort, in Stan (`spec_change3.stan`, `spec_change.R`). A second effort proxy is worth having here, since a
species count saturates. With a trend *b* that is linear on the logit scale, an error in what is called stable shifts
each species by the slope *k* of its own effort curve times the same amount, so compare *b*/*k*, and only within one
kind of effort. A constant *b* on a sloping surface is a front moving at speed *b* / |slope|, which gives the arrows.

**Smooth decomposition of the records** (`experiments/spacetime`, December 2026; under way). All species fitted together
from the raw records, not from finished maps: some 25 smooth patterns, plus 10 factors that are free in each square and
stand for the observers. On the left-out squares of `maps test` the log loss is 8% lower than now (folds not used for
tuning), in every class of rarity. It sees the related species of a left-out square, the present model only their number.
With three-year periods, a smooth curve for each species and patterns of map x curve predict hidden blocks better than
maps that stand still. The known spreaders are all in the top 2% of growth. The patterns come out rotated from one random
start to the next: turn them to principal axes before reading them (the first four static ones and the first one of change
are then the same, correlation 0.95 or more). A prior that decays over the patterns did not help.

Trends are known only up to a gauge: a drift of the observers, times how much each species depends on them. If most species
stand still, that is at most 10 to 14% of the variance of the trends, and about three quarters or less of it is a straight
line in time; the rest is small. The common level is an assumption, and matters: if the effort behind a listed species had
really changed by half a doubling since the 1990s, 71% or 34% of species would be growing, and not about half. Stable species
chosen by experts would settle it. Splits (Leptidea juvernica from L. sinapis) are another matter: merge them.

**Non-stationary smoothness.** A spline assumes the same smoothness everywhere, but ranges have sharp edges in some
places and not in others. Options: kernels learnt from a matrix or tensor decomposition of all species, or
smoothing in the space of climate and vegetation instead of the map. An LDA of species by square with 20 to 50
components was tried (`tensors.R`). Tried on top of the shared priors: the main patterns (5 or 12) of the fitted
surfaces as extra terms with a learnt prior. No gain with 5, worse with 12. Those patterns come from surfaces that are
already smooth, so they cannot bring sharp edges; a decomposition of the records themselves, or environmental data,
might.

**Other engines.** Approximate GPs. INLA worked in 2015 (`trichomaps.R`, end); a full GP in Stan was too slow
(`gp.stan`). Any engine can be compared with the present one on held-out squares
(`heldout.py`).

**Migration forecasts.** Predict migrant observations from 850 hPa theta-e and low-level winds over an area reaching
to the south-east of Finland. Needs daily records, so another download than the one here.

**More on the web site.** Click a square to list its species by probability; compare two species or two map sets; show
all recorded squares, not only the surprising ones; the other map sets.

**More species.** The other micros: Gelechiidae, Depressariidae and Gracillariidae have the most records. The page loads all
surfaces at once, about 1 kB for each species, 1.5 MB now.

## Tried and left out

About effort and priors, in December 2026, on held-out squares unless said otherwise:

- Averaging over the coefficients with a normal approximation, and not only over the smoothness: much worse. Where there
  are only zeros, it lifts the map.
- *k* log(*E* + *c*), or a square of log *E*: better than *k* log *E*, worse than the present curve.
- A prior for the plane part of the surface too: no clear gain, and bad for some species.
- Completeness of the list (count / full count) in place of the count as effort: no better.
- For the expected effort, compared with the best squares in the north: a trend of average squares is far too low there, a
  0.95 quantile still too low, record numbers as effort far too high. A quadratic surface through the full lists goes
  wild in the corners. Leaving out lists that are short for their place, in rounds, drifts too high for the caddisflies.
