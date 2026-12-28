# Diary of the space-time model

What was tried, with which settings, and what came out, so that a tuning can be done again after a change. Newest first.
Log losses compare only within one hidden set and one version of the data. Fits: MAP by Adam, 700 steps, some 50 s each.

## 2026-12-28: do the maps go too far north?

Marko pointed out Nycteola degenerana in western Lapland, Janne Eilema lutarella. `check_north.py 4`, butterflies and macros of 100 squares
or more. No setting was changed.

Finished maps against 29 squares north of 720 with over 0.6 of a full list since 2015 (they were in the fits, and 12 years of finds are not
three years of a full search): 424 species, expected 5,586, found 5,279; found per expected 0.54 / 0.95 / 1.44 (10%, median, 90%). N.
degenerana 17.6 and 17, but in the 8 squares of the west at 750 to 760 with over 0.4 of a list 3.5 and 0. E. lutarella 11.1 and 7: none in the 7 squares north
of 730 with p 0.4 to 0.74. The spread of the scores is 1.6, not 1, so single species miss by more than chance, both ways. Worst: Ochropacha duplaris
25.7 and 17, Macaria alternata 11.0 and 2.

Hidden blocks (seed 12), 2018 to 2026, north of 705, finds per predicted at the effort there was:

| km beyond the third northernmost find | behind | 0 to 30 | 30 to 80 | 80 to 150 | over 150 |
|---|---|---|---|---|---|
| seen per predicted | 1.10 +- 0.02 | 1.11 +- 0.15 | 1.08 +- 0.15 | 0.69 +- 0.12 | 0.46 +- 0.12 |

| beyond it, by p on the map | to 0.05 | 0.05 to 0.2 | 0.2 to 0.4 | 0.4 to 0.6 | over 0.6 |
|---|---|---|---|---|---|
| seen per predicted | 0.80 +- 0.24 | 0.60 +- 0.13 | 0.84 +- 0.12 | 1.03 +- 0.20 | 1.11 +- 0.14 |

So dark areas beyond the finds are right on average, and the pale edge goes too far. Growing species and the west (e < 345) do not differ from the
rest. North of 720 the ratio does not fall with effort (1.03 to 1.11 from 0.2 of a full list upwards), so the step to a full list is not the cause.

## 2026-12-26, night: moved into the package

The model is now `src/species_maps/spacetime/`, run by `maps model`. Entries below name the files as they were: `spacetime.py` is
fit.py, data.py and smooth.py; `extra.py` added.py; `now.py` and `fields.py` maps.py; `draw_change.py` atlas.py; `final.py` is `maps model`.
No setting was changed. On the same input the moved code gives the old fit to the last digit. Then the effort components were learnt
from the whole present download (they were from an earlier run without the border records), and everything refitted. Against the
published maps: median correlation 0.9998 (5%: 0.995), log area ratio -0.002 +- 0.015, changes 1.000 (0.996), 849 clear national changes
against 841, none with the opposite sign.

Length of fronts: by neighbours in two directions it was 21% too short for a front straight from west to east, and its speed 27% too high.
Now in four directions, within 5 to 6%. Speeds in change.csv fall by 3% in the median.

`check_zero.py` with fit 0, which has seen the traps: left in macros +0.06 +- 0.04, to 2006 +0.25 +- 0.11, in the north +0.14 +- 0.06;
butterflies on transects -0.08 +- 0.10. `check_groups.py 4` as before the move (0.99, 0.97, 0.96, 0.95). `planted.py`: corrected trends move by
0.05 per decade at most, as with another random start; counts by 0.16 to 0.18.

## 2026-12-26, late night: species added afterwards, and the site

`extra.py` fits even and odd years of the two-year species, and Leptidea juvernica from 2012, to finished fits: shared parts fixed, own
loadings by Newton's method with the same priors. `extra.py check`, 60 ordinary species of butterflies and macros against their fits:
maps correlate 0.995 (10%: 0.981), changes 0.983 (0.899), log area ratio -0.02 +- 0.06 now and 0.00 +- 0.07 in the 1990s. The records of
the schemes are left out there, which may be the difference.

The page computes the maps from 60 + 16 patterns, and 20 for the uncertainty, a byte a number: 0.85 MB packed for 2,269 species and all periods,
1 to 3 ms a map. The year slider uses the uncertainty of the whole change (1991-99 to 2021-26) for all years.

## 2026-12-26, night: maps for now, and the observers of the north

`now.py` gives the logits of all species by period on the 3,871 squares of the site. The first maps were wrong in the north: Boloria
eunomia nearly white in Lapland. Maps took the observer factors of the best-searched 5% of square-periods, which are in the south, but
in the north these factors, free in each square, hold much of the fauna itself (+5 logits for B. eunomia). Now each square
gets those of the best tenth near it (`fields.observers`, Gaussian of 80 km). In the 40 best squares by band, S to N, species
expected / found in 2021-26 and correlation of species frequencies:

| maps | 660-690 | 690-720 | 720-745 | 745-780 |
|---|---|---|---|---|
| observers of the south | 732/802, 0.97 | 569/451, 0.94 | 349/126, 0.72 | 131/74, 0.63 |
| observers near by | 741/802, 0.98 | 549/451, 0.94 | 359/126, 0.81 | 179/74, 0.84 |
| the site (2000-26) | 852/802, 0.97 | 605/451, 0.92 | 358/126, 0.85 | 181/74, 0.90 |

Not held out: these squares were in the fits. The atlas had the same error: northern species too pale, and national declines too large
where the south lost most (B. eunomia -0.90 to -0.43, Colias palaeno -0.31 to -0.07). Log ratios correlate 0.989 with the earlier, no
clear change turned round. Trends on the logit scale, and all checks of them, do not depend on this.

- Search is now 1.0 of a complete list in three years, as on the site, and not 0.6. The best squares get to about 0.6, so it is a step beyond
  the data. Area against the site: median 0.8 at 1.0, 0.47 at 0.6 (southern observers, before the fix).
- 2024-26 against 2021-26: correlation 0.9996 (median), area within 0.84 to 1.16 (90%). The mean of the two periods is used.
- Doubt about the level: "most species stand still" would have been wrong by 0.12 to 0.20 doublings of effort a decade for macros, by
  -0.02 to 0.07 for butterflies. Micros and the searched-for now carry 0.15 as a standard deviation. Clear national changes of micros
  fall from 51% to 27% of species, of the searched-for from 48% to 27%.
- `check_groups.py 4`, hidden blocks seed 12, change seen per predicted: butterflies 0.99, macros 0.97, searched-for 0.96 +- 0.10, micros
  0.95 +- 0.03; for cells called certain, up and down apart, 0.96 to 1.03 in all groups. So micros are not exaggerated given effort; their
  level is what is not known.
- Contours in the atlas: 95% of the sharp colour steps between neighbours lay on the cut at two standard deviations. It is now a fade from
  one to three. Colours: green gained, pink lost.
- Size: 2,224 species with 10 squares, all 12 periods, as 40 + 12 patterns in 8 bits: 0.64 MB packed, rms error of p 0.005 (0.012 for the worst
  species). Maps byte by byte, one period: 2.34 MB.

## 2026-12-26, later still: records on the borders of squares

`maps fetch` now also gets the records that laji.fi gives no square (`laji.fetch_border`), and `sources.border` puts them
in the square with most of their bounding box, if that is at least half and the box at most 10 km wide. 300,000 of 421,000 records
pass, two thirds of them from Syke's transects. Test, 2024 to 2026: the species is known from that square by other records
in 79 to 91% of cases, from its neighbours in 52 to 64%; ordinary records of the same squares give 77 and 50%.

Species-square-years more than before: 1990s 0.1%, 2000s 0.2%, 2010s 1.3%, 2020s 4.3%, so their absence was a drift too.
Species-squares since 2000: 512,864 to 519,770. Those of the three schemes are kept out of the ordinary rows of the model.

The present maps (`maps fit`, years 2000 to 2026) with them, against without: median correlation of the fields 0.9996
(lepidoptera-2026), 0.9997 (other macros), 0.9986 (micros), 1% of species below 0.988, 0.985 and 0.981. Most changed: Catocala elocata
0.86, Gynnidomorpha minimana 0.92, Epinotia sordidana 0.96. The sum of p grows most for Euphydryas iduna (1.29), Nola estonica (1.20)
and Boloria polaris (1.18).

The refit with them (settings as before): changes correlate 0.998 with the fit before, and no species went from surely up to
surely down or back. Surely growing / declining: butterflies 34 / 27 of 95 (were 35 / 24), macros 393 / 135 of 754, micros
193 / 198 of 760, searched-for 63 / 58 of 253. The bog and northern butterflies decline as before (Boloria eunomia -0.90, Coenonympha
tullia -0.68, Pyrgus centaureae -1.35); Colias palaeno -0.31 +- 0.19, not sure for the country but clear in the south on the map.

Sizes on hidden blocks (seed 12): seen per predicted 0.95 +- 0.01, was 1.00, so changes may now be some 5% too large. The
best multiplier of the change patterns for species under 50 squares is 1.6 +- 0.2, too small as before. Planted drifts come out
as -0.05 at most, no more than another random start does (-0.05 for butterflies). Log losses do not compare: the data differ.

## 2026-12-26, late: Syke's butterfly transects set the level

Janne doubted that NAFI has a constant effort, and its guidance agrees: it asks for the number of days and the individuals
seen, but says nothing of how to search, nor that the list be complete. Syke's transects on farmland (HR.3431, in laji.fi) have a
fixed path, a box of 5 m around the observer and a walk at least every two weeks from May to August: 428 routes, 1999 to 2026,
no year missing, 123 routes with 5 years or more, some 7 walks a year in the median route to 2010 and 9 to 15 after.

`monitoring.py transects`; a series of its own, effort = walks (4 or more in the year), no drift: 413 routes, 1,981 route-years.
NAFI to 2008 now has a drift too, as the later part had. The hold of butterflies at their level of 2006 to 2008 is gone from
`gauge.py`. Raw species per route-year stay between 23 and 31 in all periods, without a clear trend.

Went wrong on the way: 38 routes cross the border of a 10 km square and have no square in laji.fi. They were dropped at first,
with 27% of all records and half of the recent ones. They now have the square of their centre (`transects_places.parquet`; the
same as the square for all 390 that have one). Records without a square are not in the ordinary download, of any
collection (`laji.parse` drops them). Counting only the six collections with most of them, that is some 6,000 records in
1991-1999, 84,000 in 2000-2009, 145,000 in 2010-2019 and 185,000 in 2020-2026, the last some 8% of all.

`check_zero.py 0.1,4,10,STEADY`, logits per decade left in unseen places, 0 is right:

| NAFI to 2008 | transects all | from 2007 | south-west | south-east | north | spread | NAFI to 2008 | macros all | to 2006 | north |
|---|---|---|---|---|---|---|---|---|---|---|
| steady | +0.05 | +0.11 | +0.11 | -0.04 | +0.19 | 0.38 | -0.03 | +0.08 | +0.26 | +0.12 |
| **drifts** | -0.02 | +0.04 | +0.07 | -0.10 | +0.06 | 0.37 | +0.03 | +0.08 | +0.25 | +0.12 |
| no change at all | -0.13 | -0.09 | +0.21 | -0.30 | +0.05 | 0.66 | +0.08 | +0.17 | +0.43 | +0.31 |
| error | 0.10 | 0.13 | 0.15 | 0.13 | 0.12 | | 0.14 | 0.04 | 0.11 | 0.06 |

The two cannot be told apart by this test. "Drifts" was taken because the method of NAFI is not constant. Transects to 2006 alone
say nothing (error 0.6). Weak: butterflies before 1999, where nothing steady exists, and species of forests and bogs.

In these tables "left" is what the model misses: + means that species grew more in the traps or on the routes than the model says.

The refit with these settings (12 runs in 13 minutes; checks and atlas 4 more):

- Sizes on hidden blocks (seed 12, 2 runs): seen per predicted 1.00 +- 0.01, multiplier of the drift 1.04 +- 0.03, of the change
  patterns 0.96, of species' own curves 1.07. By species under 50 squares: change patterns 1.14 +- 0.22.
- Planted drifts of 0.15 to 0.18 per decade come out as -0.03 to -0.04 (all species) and -0.02 to +0.01 (micros only), the group
  level included. Another random start alone moves the median by up to 0.055 (butterflies) and 0.02 (others), so the level of
  butterflies is known to some 0.05 per decade at best.
- Group medians of the log ratio 1991-99 to 2021-26, surely growing / declining: butterflies +0.04, 35 / 24 of 95; macros
  +0.18, 393 / 137 of 754; micros 0.00, 186 / 191 of 759; searched-for -0.02, 62 / 55 of 252. With the one straight line of the
  afternoon macros were -0.04, 248 / 301. Correlation with those changes 0.94; ten species went from surely down to surely up or
  the other way, all of them macros but Favonius quercus.
- Families: Tineidae 0 up, 13 down of 27; Coleophoridae 9 / 22 of 63; Nepticulidae 8 / 11 of 37; Sesiidae 5 / 1 of 12.
- Janne's species keep their directions. Lycia pomonaria is weaker (-1.21 to -0.59). Tethea ocularis stands still in the
  country (-0.05 +- 0.11) but declines around Parikkala (YKJ 680-685:361-365): p 0.37 in the 1990s, 0.21 in 2021-26, log ratio
  -0.58 +- 0.29. Records there are few and no trap has it.
- Many of the sure declines of butterflies are species of bogs and of the north (Pyrgus centaureae, Boloria eunomia, aquilonaris,
  freija, Coenonympha tullia, Erebia embla, disa), just where the transects do not go.
  Janne finds declines in bogs and in the north credible.

- Suspicious: several common butterflies lose ground in the same area, North Karelia. Raw shares there (YKJ 689-703:360-373), NAFI
  square-years with 15 or more butterflies, 1991-99 / 2000-08 / 2009-17 / 2018-26, and transect-years, 1999-2005 / 2006-12 /
  2013-19 / 2020-26 (22 routes, only 16 route-years in the last):

  | species | NAFI | transects | the decline |
  |---|---|---|---|
  | Pieris brassicae | 0.40 0.39 0.18 0.12 | 0.38 0.21 0.09 0.31 | supported by NAFI |
  | Pieris rapae | 0.39 0.55 0.32 0.26 | 0.68 0.38 0.45 0.50 | supported by NAFI, weakly |
  | Papilio machaon | 0.71 0.60 0.54 0.51 | 0.19 0.41 0.45 0.31 | open |
  | Anthocharis cardamines | 0.73 0.81 0.75 0.75 | 0.81 0.68 0.91 0.94 | not supported |
  | Colias palaeno | 0.46 0.54 0.46 0.60 | 0.19 0.17 0.43 0.56 | not in these shares, but Janne finds it credible |

  So some regional drift of butterfly observers is probably left there.

A lead, not tested: Suomen suurperhosatlas (HR.209) has up to 87,000 records a year and stops in 1997. That may be behind what is
left in macros to 2006 (+0.25).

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

The refit with these settings was stopped before its end, when the transects were found.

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
