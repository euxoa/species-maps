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

Without the schemes trends are known only up to a gauge: a steady drift of the observers, times how much each species depends on effort.
`gauge.py` takes it out as one straight line, set so that most species stand still, or by the stable species listed in
`species.toml` (none yet). Tested with planted drifts, half of the records dropped in the 1990s and none now, of all species
or of micros only: counts shift by 0.15 to 0.17 per decade on the log scale, corrected trends by 0.06 at most and 0.03 for
the micros-only drift. The observer factors do most of that work; correcting along them once more made runs less alike.
The level is an assumption without the list, and matters: had effort behind a listed species really changed by half a
doubling since the 1990s, about 70% or a third of species would be growing, and not half. By simulation, 10 to 20 really
stable species give the level to 0.03 to 0.09 doublings per decade. Splits (Leptidea juvernica from L. sinapis) are merged.

Maps of change (`change.py`, `draw_change.py`): gains and losses from 1991-99 to 2021-26 for 1,860 species with 30 squares
or more, with uncertainty from eight fits with random weights for 50 km blocks, and speeds of fronts. The sizes of change
are right: in blocks where the species was hidden, change seen is 0.98 (+- 0.01) of change predicted, beyond what changed
effort does (`check_change.py --boot`, blocks not used for tuning). An earlier figure of 0.71 was an error of the test, which
took the difference of two separate fits and so counted the noise of their observer factors as predicted change. Species
with under 50 squares are the exception: their regional change comes out too small (best multiplier 1.1 to 1.5 on three
hidden sets; it was 0.7 to 0.9, too large, before the stricter prior). The test says that the sizes of change in the records at
equal effort are right, not that the change is nature: observers who drift by region and group would pass it too.
Do not test change by the plain correlation of predicted and seen: most of what is
seen is a change of effort, and maps that stand still do almost as well. The model's date of arrival and the first record
in well-searched squares correlate by 0.5 to 0.6 for the big spreaders, 0.3 for the median one. Fronts mean nothing for
migrants (Helicoverpa armigera) or outbreaks (Lymantria).

The model as it is, in `spacetime.py` (logit scale; 2,403 species, 19,445 square-periods and 15,964 rows of the schemes, 12 periods of three years, 1991 to
2026):

- Nature, standing: 20 patterns over the map times loadings of species. Smooth: Matern 3/2, 300 km plus some 100 km.
- Nature, time: a curve for each species, the same in all the country, and 8 patterns of map (250 km) x curve in time x
  loadings. Curves: Matern 3/2 over 4 periods (12 years), centred, so nothing in them makes a trend go on.
- Observers, known effort: the species count of the square-period, weighted by the three LDA components of families as in
  METHOD.md, through a curve with three coefficients for each species.
- Observers, free: 10 factors with a value for each square and one for each square-period, times loadings of species. No
  smoothness in space or time, no groups given; they find butterflies against moths and so on by themselves.
- Observers, drift: smooth in space (250 km) and time (12 years), as a factor on effort, for each of four groups: butterflies,
  macros, micros, and those searched for (miners, case-bearers, clearwings). Only in the ordinary rows.
- The national monitoring schemes in rows of their own, place x year, with known effort (nights, walks, days) and effects of the
  place: Nocturna for macros, Syke's transects on farmland for butterflies. These have no drift, so they tell drift from
  change, with a common change for these two groups. NAFI, for butterflies, has no constant method: it is two series, to 2008
  and after, each with a drift of its own, and tells only species apart.
- What no scheme fixes: the level of micros and of the searched-for, where one straight line for each group (`gauge.py`) makes most
  species stand still. Butterflies before 1999, and those of forests and bogs, have little or nothing steady behind them.
- Missing: regional drift of micros and of the searched-for is estimated, but nothing independent checks it.
- Priors of the time part: species curves 1 (was 2, which made them 10% too weak); loadings of the change patterns 3, times
  1 + 2000 / squares, as regional change of rare species was too large. The strength of the patterns (3 or 6) hardly
  matters, nor do 12 years against 7. Averaging three fits lowers the hidden log loss by 1.4%, more than any prior did.

The schemes are in laji.fi and public (CC BY): traps for moths since 1993, butterfly
transects since 1999, NAFI since 1991 (`monitoring.py`). In traps
that the fit has not seen, the trend that the model misses fell from +0.32 to +0.08 (+- 0.04) logits per decade for macros, in the
north from +0.47 to +0.12 (`check_zero.py`). All tunings and their numbers are in `experiments/spacetime/DIARY.md`.

Next, in this order:

1. What is left in macros to 2006 (+0.25 per decade in unseen traps). The atlas of macros (HR.209) stops in 1997: try it as a
   series of its own.
2. The site is built from this model (`maps web`) but not published yet. Then: move the model into the package in place of the old engine,
   one command from data to site, and rewrite METHOD.md, which still tells of the old one. Open: whether the north, where the old
   maps still rank species slightly better, can be improved.
3. Competition between species of a genus where one rises and the other falls (`suspects.py`). Climate, habitat and mixed-up
   identifications look the same, so timing within squares would have to show it.

**Two-year species again.** The list of species mapped by even and odd years is partly a guess and partly from old models. The new model
can ask it of every species: are even and odd years different at equal search, and where, as the good years can alternate by region. Old
models hinted at a two-year cycle in a Crambus, which is not known from the literature: a good first case, and a reason to look
at micros too, which have none on the list.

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
