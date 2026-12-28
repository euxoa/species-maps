# Ideas

Not plans.

**The model of the site** (`spacetime/`, METHOD.md; numbers of all tunings in `experiments/spacetime/DIARY.md`). Next, in this order:

1. **The north**, where the older model still ranks species slightly better in the best squares. Its maps
   of the same species are in `data/runs/*-2026` for comparison (their project files are in git at 8578ff0). There is no general excess
   (`check_north.py`), but single species miss by more than chance, both ways, and the pale edge goes too far. Lapland changes quickly
   from forest to fell, which one smoothness for the whole country cannot follow. Plants might, see below.
2. What is left in macros to 2006 (+0.25 log odds per decade in unseen traps). The atlas of macros (HR.209) stops in 1997: try it as a
   series of its own.
3. A list of species known to be stable, for the level of micros (`species.toml`, empty now). By simulation, 10 to 20 really stable
   species give it to 0.03 to 0.09 doublings of effort per decade.
4. Competition between species of a genus where one rises and the other falls (`suspects.py`). Climate, habitat and mixed-up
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

**Plants as covariates**, for sharper borders and for the north. laji.fi has the archive behind Kasviatlas, Kastikka (HR.3931, Kevo HR.3973, Oulu
HR.3971; CC BY): 6.8 million records of vascular plants, 4.8 million since 1990. Over 200 records in 90% or more of the squares in every
part of the country, Lapland too (since 1990: 64% north of 750), so far more even than moths. The same kind of model would give some 20 to 50 plant
patterns, corrected for effort, and these would enter the maps of the moths next to the smooth patterns, with a prior of their own: forest
line, mires, rich soils and sand come with the plants. The food plants of a species could be tried too. Test with hidden blocks and
`check_north.py`. Climate (temperature sums on a 10 km grid) is simpler but says less, and is itself smooth.

Patterns of surfaces that are already smooth cannot bring sharp edges: the main 5 or 12 patterns of the fitted book maps, as extra terms, gave no gain
and a loss.

**More on the web site.** Click a square to list its species by probability; compare two species; show
all recorded squares, not only the surprising ones; the caddisflies.

## Tried and left out

Other engines, before 2026: INLA worked, a full Gaussian process in Stan was too slow. The present model is a Gaussian process of low rank already, and
its uncertainty comes from refitting, so another engine would need a reason of its own.

About effort and priors in the model of the books, in December 2026, on held-out squares unless said otherwise:

- Averaging over the coefficients with a normal approximation, and not only over the smoothness: much worse. Where there
  are only zeros, it lifts the map.
- *k* log(*E* + *c*), or a square of log *E*: better than *k* log *E*, worse than the present curve.
- A prior for the plane part of the surface too: no clear gain, and bad for some species.
- Completeness of the list (count / full count) in place of the count as effort: no better.
- For the expected effort, compared with the best squares in the north: a trend of average squares is far too low there, a
  0.95 quantile still too low, record numbers as effort far too high. A quadratic surface through the full lists goes
  wild in the corners. Leaving out lists that are short for their place, in rounds, drifts too high for the caddisflies.
