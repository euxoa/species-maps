# Ideas

Not plans. The old scripts mentioned here are not in this repo (see CLAUDE.md, History).

**The model of the site** (`spacetime/`, METHOD.md; numbers of all tunings in `experiments/spacetime/DIARY.md`). Next, in this order:

1. **Two-year species** (`experiments/cycles`, December 2026; results in `output/cycles`). Done: every species asked for a cycle, by square and
   year. Left: take the list into the site in place of the present one, and show there where even or odd years are good.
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

**Two-year cycles** (`experiments/cycles`: cycles.py 1, cycles.py 2, rank.py, draw.py; some 6 minutes). Logistic regression of finds by square
and year, one species at a time, on the finished model, the effort of that year, good and bad years at random as smooth fields, and a
field that changes sign every year, all with 80 km smoothness. How common cycles are is learnt from all species, northern ones apart.
Of 2,223 species with 15 square-years or more, 40 have a cycle with probability over 0.8 (odds of a find at least twofold between good and
bad years somewhere in the range).

- Expected ones: Oeneis jutta, Erebia ligea, Pyrgus centaureae, Yezognophos vittaria, the Xestia. In these the phase changes over short
  distances: even years in north-western Lapland, odd in the east and south, as Mikkola wrote of Xestia in 1976.
- Not expected: Crambus heringiellus, C. hamella, C. alienellus (odd years in all the country), Pediasia truncatellus, Agriphila biarmicus,
  Eudonia aequalis, Phiaris schulziana, Dichomeris juniperella, Choristoneura albaniana; and Sympistis heliophila and
  Lasionycta secedens (even years in the north-west).
- On the site's list without a cycle in the data: the Boloria, Lopinga achine, Aporia crataegi, Euphydryas maturna, Favonius quercus,
  Lasiocampa quercus, Lycaena phlaeas, Trichiura crataegi. Too few data: Xestia atrata, X. brunneopicta, Apantesis quenseli. Unsure:
  Erebia disa, E. embla, Cosmotriche lobulina.
- Checks (check.py, traps.py): the patterns ++-- and +--+ give 2 false ones in 1,484 tries, against 17 in 742 for the cycle in the same species.
  In the traps of Nocturna, which run in all years, the phase is the same in 25 of 26 cases. Halves of the period fitted apart
  have the same phase in 68 of 69 regions where both are clear. Exception to the traps: Yezognophos in north-western Lapland.
- Collectors who follow the cycle: they do visit more in even years in western and in odd years in eastern Lapland, but with the species count
  in the model ordinary macros have no tilt left (odds 0.94 to 1.06). Without any effort control the phase of all 40 clear cases in
  northern Lapland is the same. What it cannot rule out: collectors who come for one species at the right week and place.
- Power is low in Lapland: a planted tenfold local cycle is found in a third to two thirds of species with 60 finds there, seldom with
  fewer. So no cycle found means little for rare species.
- Not looked at: does the phase or strength change in time? Crambus heringiellus and C. alienellus are clear only since about 2006.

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
