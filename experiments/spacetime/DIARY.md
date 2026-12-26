# Diary of the space-time model

What was tried, with which settings, and what came out, so that a tuning can be done again after a change. Newest first.
Log losses compare only within one hidden set and one version of the data. Fits: MAP by Adam, 700 steps, some 50 s each.

## 2026-12-26, night: the monitoring schemes inside the fit

New in `spacetime.py`: rows for the schemes (`schemes.py`), a drift of observers by group and region, a common change by group.
Their records are taken out of the ordinary rows; before, they were 25 to 31% of species-square-years in 1997 to 2005, so
their coming and going was itself a drift. Groups: butterflies, macros, search (miners, case-bearers, clearwings...), micros.

`check_zero.py`: fits without the traps and forms of a third of the 50 km blocks; then the trend that is left there after the
model's change, logits per decade (error with good and bad years). 0 is right.

| model | macros all | to 2006 | from 2007 | south-west | south-east | north | spread between species | butterflies to 2008 |
|---|---|---|---|---|---|---|---|---|
| afternoon's, linear gauge (has seen the traps) | +0.32 | +0.59 | +0.25 | +0.10 | +0.21 | +0.47 | 0.33 | +0.04 |
| drift, lamD 0.1 | +0.11 | +0.26 | +0.14 | -0.03 | +0.08 | +0.13 | 0.25 | +0.02 |
| drift, lamD 1 | +0.11 | +0.27 | +0.15 | -0.04 | +0.07 | +0.15 | 0.25 | +0.01 |
| drift, lamD 10 | +0.13 | +0.30 | +0.15 | -0.04 | +0.07 | +0.20 | 0.25 | +0.01 |
| and common change, lamD 0.1 | +0.07 | +0.24 | +0.15 | -0.04 | +0.02 | +0.11 | 0.24 | +0.01 |
| and common change, lamD 0.01 | +0.08 | +0.25 | +0.15 | -0.01 | +0.02 | +0.11 | 0.23 | +0.02 |
| the same, lamD 0.1, time scale 2.5 periods | +0.07 | +0.24 | +0.14 | -0.03 | +0.04 | +0.10 | 0.25 | 0.00 |
| late NAFI as its own series, common 1 | +0.08 | +0.22 | +0.15 | -0.03 | +0.03 | +0.11 | 0.25 | -0.01 |
| **the same, common 10** | +0.09 | +0.24 | +0.14 | -0.03 | +0.04 | +0.12 | 0.25 | -0.02 |
| error | 0.04 | 0.11 | 0.08 | 0.05 | 0.05 | 0.05 | | 0.13 |

Sizes on hidden blocks (seed 12, 2 runs, lamD 0.1, before the change to late NAFI): seen per predicted 1.00 +- 0.01, best
multiplier of the drift 1.06 +- 0.02, so the drift is in the data and not made up. Time scale 4 against 2.5 periods: log loss
411925 against 411668, nothing else changes. Kept at 4.

Went wrong on the way: NAFI was first taken out of the ordinary rows only to 2008, so that its later records came in as new
observers in 2009, and 61% of butterflies seemed to decline. Now all of NAFI is out, and 2009 on is a series of its own with a
drift of its own. After 2008 no scheme fixes the level of butterflies, and curves slide back to their mean over time where
nothing holds them; `gauge.py` therefore holds most butterflies at their level of 2006 to 2008.

The final refit with these settings (12 runs, planted drifts, `check_change.py` seed 12, atlas) was started at the end of this
entry; its results belong here.

## 2026-12-26, evening: the monitoring schemes as a yardstick

`monitoring.py nocturna|nafi` (4 minutes each), then a comparison of slopes (since replaced by `check_zero.py`). Model: the settings of the
afternoon, run 0. "Flat" is the model's trend, logit per decade, for species that the scheme says do not change: 0 is right.

| scheme and years | places, place-years | species | correlation of trends | flat |
|---|---|---|---|---|
| Nocturna 1993-2026, night macros | 69, 1257 | 588 | 0.83 | -0.17 +- 0.01 |
| Nocturna 1993-2006 | 55, 654 | 507 | 0.79 | -0.40 +- 0.02 |
| Nocturna 2004-2026 | 48, 636 | 553 | 0.71 | -0.08 +- 0.01 |
| Nocturna, south-west / south-east / north of 690 | 15 / 18 / 36 | 518 / 482 / 390 | 0.79 / 0.83 / 0.81 | -0.08 / -0.15 / -0.27 |
| NAFI 1991-2008, butterflies | 187, 2137 | 87 | 0.79 | +0.02 +- 0.06 |

- So "most species stand still", one straight line for the country, is wrong for night macros: too low, mostly before 2006
  and mostly in the north. For butterflies up to 2008 it is right.
- Not learning by new trap keepers: without the first two years of each trap the numbers are the same.
- Within traps, species per year grow by 7% per decade, individuals per night change by -5%. A likely mechanism, not tested:
  effort is measured by the number of species, so where the fauna gets richer the model sees more effort, and lowers all.
- The schemes' records are in the model's own data too, so the correlations are not from independent data.
- NAFI after 2008 cannot be used this way: it went from forms for a year with complete lists to entries for a day. The answer
  went from -0.04 to +0.29 with the definition of a day.
- Micros in Nocturna: correlation 0.34, traps record them unevenly. No yardstick.
- Nocturna has almost no records in laji.fi for 2020 to 2024. That hole is in our data as well.

Miners and case-bearers: the squares with Coleophoridae went from 102 (1991-93) to 283 (2024-26), but species-squares grew 5.3
times, Nepticulidae 4.5, Gracillariidae 7, Tineidae 6.5, Tortricidae 11.9. The effort component "micros" follows the
tortricids, so the slower growth of the others looks like decline. Free observer factors 5 and 10 (run 0) do single out
Nepticulidae and Coleophoridae, by 1 to 2 sd, but not enough. Trends of Coleophoridae by region: west -0.12, middle -0.09,
east +0.04, north -0.21 (+- 0.04); Nepticulidae -0.13, +0.02, +0.22, -0.02 (+- 0.07).

## 2026-12-26, afternoon: sizes of change

`check_change.py`, hidden 50 km blocks, seed 11 for tuning. "Multiplier": what each part of the logits should be multiplied
by to predict the hidden cells best; 1 is right. Settings are lamO (species curves), lamC (change patterns), time scale in
periods, J, few (stricter for rare species: precision x (1 + few / squares)).

| settings | runs averaged | log loss | seen per predicted | curves | patterns, by squares <50 / -150 / -500 / more |
|---|---|---|---|---|---|
| 2, 3, 4, 8, 0 | 1 | 438404 | 0.93 | 1.08 | 0.68 / 0.86 / 0.91 / 0.96 |
| 2, 3, 4, 8, 0 | 3 | 432343 | 0.95 | 1.08 | 0.72 / 0.89 / 0.93 / 0.99 |
| 1, 3, 4, 8, 0 | 3 | 432062 | 0.95 | 1.03 | 0.72 / 0.90 / 0.93 / 0.99 |
| 1, 3, 4, 8, 50 | 3 | 431978 | 0.95 | 1.03 | 0.75 / 0.90 / 0.93 / 0.99 |
| 1, 3, 4, 8, 200 | 3 | 431906 | 0.96 | 1.03 | 0.80 / 0.92 / 0.93 / 0.98 |
| 1, 3, 4, 8, 600 | 3 | 431819 | 0.96 | 1.03 | 0.89 / 0.94 / 0.93 / 0.98 |
| **1, 3, 4, 8, 2000** | 3 | **431758** | 0.97 | 1.02 | 1.07 / 1.01 / 0.94 / 0.99 |

Confirmed on sets not used for tuning, new against old settings: blocks seed 12, 454284 against 454943, seen 0.97 against
0.95; cells seed 8, 438700 against 438846. Species under 50 squares there: 1.43 and 1.51, so their change is now too small.
With bootstrap weights, 4 runs, blocks seed 12: seen 0.98 +- 0.01.

- lamO 2 or 6 and lamC 3 or 6 differed little (hidden loss against no change -7466, -7097, -7517, -7229): the strengths of
  the time part were never the problem. Fewer steps (100) also give right sizes, but a worse fit.
- An earlier 0.71 for seen per predicted was wrong: it was the difference of two separate fits, and their noise counted.
- Not tried: the 12 years of the time curves, lam and lamR, more than 8 patterns with these settings.
- Planted drifts, again with the new settings: counts +0.15 to +0.17 per decade, corrected trends within 0.06 (all species)
  and 0.03 (micros only).

## 2026-12-26, morning: is change worth having, and how many patterns

`spacetime.py`, hidden block x period cells, 800 steps, lam 3, lamR 6, lamC 3, lamO 2.

| change | seed 7 | seed 8 |
|---|---|---|
| none | 447017 | 456143 |
| own curve of each species | 441194 | 450084 |
| cp, J 8 | 437745 | 446527 |
| cp, J 16 | 437735 | |
| free space-time fields, J 8 | 437027 | |
| cp, K 30, R 20 | 442639 | |

- Under 700 steps the fits have not converged and cannot be compared.
- Decaying prior over the patterns (0.15): runs no more alike. Off. Two runs agree at 0.84 for the change surface.
- Without time (`static.py`, 25 smooth and 10 rough factors), left-out squares of `maps test`: tuning fold 75.17 to 69.32,
  folds 1 to 4 297.7 to 272.75. The version with time has not been compared with the maps of the site.
