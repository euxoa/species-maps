# Ideas

Not plans. The old scripts mentioned here are not in this repo (see CLAUDE.md, History).

**The model of the site** (`spacetime/`, METHOD.md; numbers of all tunings in `experiments/spacetime/DIARY.md`). Next, in this order:

1. **Two-year species again.** The list of species mapped by even and odd years is partly a guess and partly from old models. The new
   model can ask it of every species: are even and odd years different at equal search, and where, as the good years can alternate by
   region. Old models hinted at a two-year cycle in a Crambus, which is not known from the literature: a good first case, and a
   reason to look at micros too, which have none on the list.
2. **The north**, where the older model still ranks species slightly better in the best squares. Its maps
   of the same species are in `data/runs/*-2026` for comparison (their project files are in git at 8578ff0).
3. What is left in macros to 2006 (+0.25 log odds per decade in unseen traps). The atlas of macros (HR.209) stops in 1997: try it as a
   series of its own.
4. A list of species known to be stable, for the level of micros (`species.toml`, empty now). By simulation, 10 to 20 really stable
   species give it to 0.03 to 0.09 doublings of effort per decade.
5. Competition between species of a genus where one rises and the other falls (`suspects.py`). Climate, habitat and mixed-up
   identifications look the same, so timing within squares would have to show it.

Things to know before touching it:

- The patterns come out rotated from one random start to the next: turn them to principal axes before reading them. A prior that
  decays over the patterns did not help. Averaging three fits lowers the hidden log loss by 1.4%, more than any prior did.
- Do not test change by the plain correlation of predicted and seen: most of what is seen is a change of effort, and maps that
  stand still do almost as well. Nor by the difference of two separate fits: the noise of their observer factors counts as change.
- The test on hidden blocks says that the sizes of change at equal effort are right, not that the change is nature: observers who drift
  by region and group would pass it too.
- The model's date of arrival and the first record in well-searched squares correlate by 0.5 to 0.6 for the big spreaders, 0.3 for
  the median one. Fronts mean nothing for migrants (Helicoverpa armigera) or outbreaks (Lymantria).
- Regional drift of micros and of the searched-for is estimated, but nothing independent checks it.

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

## Tried and left out

About effort and priors in the model of the books, in December 2026, on held-out squares unless said otherwise:

- Averaging over the coefficients with a normal approximation, and not only over the smoothness: much worse. Where there
  are only zeros, it lifts the map.
- *k* log(*E* + *c*), or a square of log *E*: better than *k* log *E*, worse than the present curve.
- A prior for the plane part of the surface too: no clear gain, and bad for some species.
- Completeness of the list (count / full count) in place of the count as effort: no better.
- For the expected effort, compared with the best squares in the north: a trend of average squares is far too low there, a
  0.95 quantile still too low, record numbers as effort far too high. A quadratic surface through the full lists goes
  wild in the corners. Leaving out lists that are short for their place, in rounds, drifts too high for the caddisflies.
