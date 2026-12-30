# The method

How the maps are made, step by step, with the formulas. Each section names the file that does the work. No statistics
beyond the idea of probability is assumed.

Sections 1 to 14 are about the maps of the web site: all Finnish moths and butterflies, 1991–2026, fitted together
(`src/species_maps/spacetime/`). The maps of the books are made one species at a time and without change; section 15 tells
how they differ.

## 1. The problem

The data are records: someone saw species A in square B in year C. A square is 10 × 10 km. Nobody planned where to
look, so the records tell about observers as much as about species. Of the 3,600 squares with any records, half have
under 50 species, while the best one has over 1,800.

If a common species is missing from a square with 1,800 species, it is probably not there. If it is missing from a
square with five species, that means next to nothing. And what is true of places is true of time: there are far more
observers now than in the 1990s, they have cameras and apps, and they look for other things. Most species have more
records than before, whether they have become commoner or not.

So the model has to tell three things apart: **where a species lives**, **how that has changed**, and **what the observers
have done**. Then the map is drawn as if every square had been searched equally well in every period.

## 2. The data

- **Ordinary records** from laji.fi, 8.8 million since 1991. The years are put into 12 **periods** of three years, 1991–93 to
  2024–26. For each species, square and period we only ask whether the species was recorded at all: ten records count the
  same as one. Species found in at least four squares are modelled, 2,405 of them.
- **Monitoring schemes**, whose effort is known: the light traps of Nocturna, the butterfly transects of the Finnish
  Environment Institute (Syke), and the butterfly survey NAFI. Their records are taken out of the ordinary ones and used in
  their own way (section 7).

An area that crosses the border of a square gets no square from laji.fi. If it is small, we give it the square that has
most of it. This matters, as such records are 0.4% of all in the 1990s but some 8% now.

Code: [`sources.py`](src/species_maps/sources.py), [`data.py`](src/species_maps/spacetime/data.py).

## 3. Notation

| Symbol | Meaning |
|---|---|
| $a$ | a species |
| $s$, $t$ | a square and a period |
| $y_{ast}$ | 1 if species $a$ was recorded in square $s$ in period $t$, otherwise 0 |
| $p_{ast}$ | the probability of that |
| $E_{ast}$ | search effort in the square and period, as it matters for species $a$ (section 4) |
| $h_a(E)$ | how the chance of a record grows with effort, for species $a$ (section 5) |
| $\ell$ | log odds of a probability, $\log\frac{p}{1-p}$ |

**Log odds** are a way of writing a probability so that it can take any value: $\ell = 0$ means $p = 0.5$, $\ell = 2.2$ means
$p = 0.9$ and $\ell = -2.2$ means $p = 0.1$. Effects can then be added up without $p$ ever leaving the range from 0 to 1.

## 4. Search effort

**Count the species.** Hours spent in the field are not known, but there is a good substitute: the number of species recorded
in the square and period. The more it has been searched, the longer the list. The mapped species itself is left out of the
count; otherwise every square where it has been seen would look a little better searched just because of that.

**Several kinds of effort.** One count is not enough. A square can be well known to butterfly watchers but never have had a
light trap in it. Its butterfly list is long, and the lack of noctuid moths there means nothing. So we need an effort for
each *kind* of searching, and we have to find out from the data what the kinds are.

Latent Dirichlet allocation (LDA) was invented for sorting texts by topic. It looks at which words occur together: *goal*,
*match* and *referee* in some texts, *bank*, *loan* and *interest* in others. From nothing but word counts it finds the
topics, how much of each topic is in each text, and which words belong to each topic. A text can mix topics, and a word can
belong to several. Here a square is a text, each record is a word, and the word is the family of the species. With
$\theta_s$ for the mixture of square $s$ and $\varphi_c$ for the families of topic, or *component*, $c$:

```math
P(\text{a record in square } s \text{ is of family } f) = \sum_{c=1}^{3} \theta_{sc}\,\varphi_{cf} ,
\qquad \theta_s \sim \mathrm{Dirichlet}(1), \quad \varphi_c \sim \mathrm{Dirichlet}(0.01) .
```

Of the result we use the shares $w_{cf}$: how the records of family $f$ divide between the three components. Nobody told the
method about moths and butterflies, but this is what it found:

| Family | $w_1$ | $w_2$ | $w_3$ |
|---|---|---|---|
| Noctuidae | 0.92 | 0.00 | 0.08 |
| Notodontidae | 0.99 | 0.00 | 0.00 |
| Geometridae | 0.80 | 0.11 | 0.09 |
| Nymphalidae | 0.03 | 0.96 | 0.01 |
| Lycaenidae | 0.00 | 1.00 | 0.00 |
| Crambidae | 0.06 | 0.00 | 0.94 |
| Tortricidae | 0.00 | 0.00 | 1.00 |

Component 1 is mostly the larger moths that come to light, component 2 butterflies and others seen by day, component 3 the
small moths that need a specialist. These names are our reading; to the method they are just numbers.

**The effort behind a species** is a species count in which each species on the list counts by how similar its family is to
that of $a$. With $S_{st}$ for the list of the square and period and $f(b)$ for the family of species $b$:

```math
E_{ast} = \sum_{b \in S_{st},\, b \ne a} \; \sum_c w_{c\,f(a)}\, w_{c\,f(b)} .
```

Code: [`effort.py`](src/species_maps/effort.py).

## 5. The model of one species

Leave change and other species aside for a moment. The log odds of a record are a level, a map, and a curve for effort:

```math
\ell_{ast} = b_a + \mathrm{map}_a(s) + h_a(E_{ast}) .
```

The **effort curve** $h_a$ is a smooth curve of $\log E$ with three numbers for each species. When effort is small, twice the
effort gives about twice the odds. In a middling range it gives much more, and at the end the species is almost surely found
if it is there. That is why empty squares with little effort do not pull the map down.

Fitting this for one species at a time is what the book maps do (section 15). The new model fits all species at once, which
helps in two ways: they share their maps, and they share their observers.

## 6. All species together

**Maps from patterns.** Species do not live just anywhere. Many have their limit somewhere across the middle of Finland,
many are eastern, many keep to the coast or to Lapland. So the map of each species is put together from the same 20 **patterns**
$S_1, \dots, S_{20}$, smooth maps of the country, each in an amount of its own, a **loading** $A_{ak}$, which may be negative:

```math
\mathrm{map}_a(s) = \sum_{k=1}^{20} A_{ak}\, S_k(s) .
```

Neither the patterns nor the loadings are given: both are learnt from the records. A rare species has only its 20 loadings to
find, and the patterns have been learnt from everything else. (The same idea finds the tastes of film viewers from what
they have watched.)

**Change** is built in the same way, from three parts:

```math
\mathrm{change}_a(s,t) = \underbrace{o_a(t)}_{\text{own curve}}
+ \underbrace{g_{f(a)}(s,t)}_{\text{common to the group}}
+ \sum_{j=1}^{8} C_{aj}\, M_j(s)\, T_j(t) .
```

- The *own curve* moves the species up or down in the whole country.
- The last sum has eight patterns, each a map $M_j$ times a curve in time $T_j$, such as "more and more in the south-east since
  2005". With them a species can grow in one place and decline in another.
- The middle part is common to all butterflies, or to all larger moths (section 7).

All curves in time have a mean of zero, so the map is the average over 1991–2026 and change is what differs from it.

**Observers** come in three parts as well:

- *Known effort*, the curve $h_a(E)$ above.
- *Free factors.* Every square and every square-period has 10 numbers of its own, and every species 10 loadings for them. They
  catch what a species count cannot tell: here someone sweeps bogs, there someone breeds larvae, that one had no
  net. These numbers are not smooth over the map. This is what separates them from nature: a neighbour square has other people but almost
  the same moths.
- *Drift*, the slow common change of observers, as a factor on effort. It is smooth in space and time, and each of
  four groups has its own: butterflies, larger moths (macros), smaller moths (micros), and those that are *searched for* as mines,
  cases or larvae. If a list of 50 species takes less work today than in 1995, that goes here.

Altogether:

```math
\ell_{ast} = b_a + h_a\!\left(E_{ast}\, e^{D_{g(a)}(s,t)}\right) + \sum_k A_{ak} S_k(s) + \mathrm{change}_a(s,t)
+ \sum_{r=1}^{10} U_{ar}\,\bigl(R_r(s) + Q_r(s,t)\bigr) .
```

$D$ is the drift of the group of species $a$, and $R$, $Q$ are the free factors.

Code: [`fit.py`](src/species_maps/spacetime/fit.py).

## 7. Nature or observers? The monitoring schemes

If all butterflies become more common in the records, has nature changed or have the observers? The ordinary records cannot
tell. The model would be equally happy with either, and this is not a fault of the model: the information is not there.
Here the schemes come in. A trap that runs every night in the same garden, or a path walked every week, has a known effort
$H$, and nothing about it drifts. The schemes have rows of their own, one for each place and year, where the map and the change
of the species are **the same** as above, but the observers are not:

```math
\ell_{a,\mathrm{place},\mathrm{year}} = b_a + c_a + e_a \log H + \sum_k A_{ak} S_k(s) + \mathrm{change}_a(s,t)
+ (\text{effect of the place}) .
```

Whatever change the traps and transects see has to be in $\mathrm{change}$, and what is left over in the ordinary records
has to be drift.

- **Nocturna** (light traps, since 1993) fixes the level of the larger moths.
- **Syke's transects** (since 1999, on farmland) fix that of butterflies.
- **NAFI** (since 1991) changed its ways around 2009, so it is used as two series, each with a drift of its own. It tells
  butterfly species apart, but not their common level.

**The rest is an assumption.** For the micros and the searched-for no scheme fixes the level. There we take out one
straight line in time for the whole group, chosen so that **most species stand still**. If in truth most of them have declined or
grown, their maps of change are off by the same amount. The size of the possible error is known from the larger moths, where
the same rule can be compared with the traps: about 0.15 doublings of effort in ten years. This doubt is included in the uncertainty of
those species (section 10).

Code: [`schemes.py`](src/species_maps/spacetime/schemes.py), [`gauge.py`](src/species_maps/spacetime/gauge.py).

## 8. What smooth means, and other prior knowledge

The model has some hundred thousand numbers to learn. Left alone it would explain every single record, chance included. It is held back by
**priors**: statements of what is plausible before seeing the data. In practice each is a penalty, and the fit looks for the
best balance between explaining the records and paying little.

- **Maps are smooth.** A pattern is a random surface where nearby squares have similar values. How similar depends on
  the distance $d$, by the Matérn function

```math
\mathrm{corr}(d) = \left(1 + \tfrac{\sqrt 3\, d}{L}\right) e^{-\sqrt 3\, d / L} ,
```

  with the length $L$ = 300 km, and a smaller part with 100 km for detail. For change $L$ = 250 km.
- **Time is smooth** too, by the same function with $L$ = 12 years. Nothing in it makes a trend go on: where the data are silent, a curve
  returns to its mean.
- **Numbers are small unless needed.** Each loading has a normal distribution around zero as its prior.
- **Rare species change like others.** The fewer squares a species has, the more its regional change is held back, as it would mostly be
  noise.
- **Effort curves are alike.** Each species has its own, drawn towards the average one.

How strong these should be was found by hiding parts of the data and predicting them (section 13).

The fit is the most probable set of numbers (the *posterior mode*), found by moving downhill in small
steps. It takes about a minute on the graphics processor of a laptop.

Code: [`smooth.py`](src/species_maps/spacetime/smooth.py), and `penalty` in [`fit.py`](src/species_maps/spacetime/fit.py).

## 9. As if every square were equally well searched

The fitted model gives $p$ for any effort we choose. For the map we want the same quality of search everywhere and in every period, but
as a species count that is not the same number everywhere: even a perfect search finds fewer species in Lapland than on the
south coast.

So we need to know how long a complete list is in each part of the country. Squares where the search is nearly complete tell
that. They are recognised from repetition: if almost all species of a square have been seen in many years, there is little
left to find, but if many have been seen in one year only, there must be many more not seen at all. With $f_1$ species seen
in exactly one year and $f_2$ in exactly two, the full number is estimated as

```math
\hat S = (\text{species seen}) + \frac{f_1^2}{2 f_2} .
```

This is the Chao2 estimator. A list is taken as nearly complete if it has over 75% of its estimated full number and is not a
short one. A plane on the log scale is fitted to these squares, for each effort component. For a butterfly like *Gonepteryx rhamni*
the full list is worth about 85 species in the south and 40 in the far north.

The map is the model at that effort, with

- the drift left out,
- the free observer factors set to those of **good observers nearby**: the average of the best-searched tenth of square-periods
  around, within some 80 km. (The best of the whole country will not do. They are in the south, and with them
  northern species came out far too pale.)

**So the shade on a map is the probability that the species would have been recorded in the square in three years, had the square
been searched nearly completely by good observers.** It is not abundance. Even the best squares reach only some 60% of
a full list in three years, so the maps go a little beyond what anyone has done.

Code: `full_lists` in [`effort.py`](src/species_maps/effort.py), [`maps.py`](src/species_maps/spacetime/maps.py).

## 10. How sure is it?

The whole model is fitted **eight times**. Each time the country is cut into blocks of 50 × 50 km, and each block gets a
random weight: some count double or more, some hardly at all. This is the *Bayesian bootstrap*. What depends on a few
places changes from one fit to the next, and what the whole country agrees on does not. The map is the mean of the eight
(on the log odds scale), and their spread is the uncertainty.

For micros and the searched-for, the doubt about their level (section 7) is spread over the eight fits too: each gets a
somewhat different answer to "what did the observers do".

## 11. Maps of change

- **Now** is the mean of $p$ over the last two periods, 2021–2026. **Then** is the mean over the first three, 1991–1999.
- **Change** is the difference. It is shown at full strength only where it is clear. With $z$ for the change of log odds divided by
  its uncertainty (standard deviation), nothing is shown up to $z = 1$, everything from $z = 3$ on, and between them a smooth share $u^2(3-2u)$,
  $u = (z-1)/2$. So **pale means small or uncertain**.
- Change is shown for species with at least 30 squares.
- **Fronts.** Where $p$ crosses one half we draw a line, then and now. The speed of the front is the area won in a year divided by
  the length of the line. It means nothing for migrants.

Code: [`change.py`](src/species_maps/spacetime/change.py), [`atlas.py`](src/species_maps/spacetime/atlas.py).

## 12. Special cases, and drawing

- **Two-year species.** Some species, most of them northern, are found mainly in even or in odd years. They get maps from even and
  from odd years as well. These are added to the finished fits: the patterns and observers stay, and only the
  numbers of the species itself are fitted. The list comes from a
  separate analysis of all species ([report](reports/two-year-cycles.md)).
- **Split species.** *Leptidea juvernica* was told apart from *L. sinapis* only in the middle of the period. They are counted
  as one, and *juvernica* gets a map of its own from 2012, without change.
- **Shade** follows $p^{0.8}$, which brings out low probabilities a little. The scale is the same for all species.
- **Dots** are finds since 2021 that the model did not expect, in squares with $p < 0.2$. A filled dot means that the
  species has been found in the square in at least three years since 2015, a ring that in fewer. All filled dots are shown, as there may be a population that
  the smooth map misses, and rings only up to 12 marks in all, the least expected first. Migrants and strays that come to a good trap every
  year get filled dots too. Species found in fewer than four squares have no shades, only marks.
- **In the browser.** The site does not hold finished maps. All of them are again put together from patterns (60 for the maps,
  16 for change, 20 for uncertainty), and the browser adds them up when a species is chosen. The error is
  about 0.003 in $p$.

Code: [`added.py`](src/species_maps/spacetime/added.py), [`web.py`](src/species_maps/web.py), [`app.js`](web/app.js).

## 13. Does it work?

Parts of the data are hidden, the model is fitted to the rest, and then it has to predict what was hidden. The hidden parts are whole
50 km blocks for a fifth of the species at a time.

| Question | Test | Answer |
|---|---|---|
| Is where species live right? | log loss on left-out squares (the model without time) | 8% lower than that of the book maps, in rare and common species alike |
| Is there change at all? | predict hidden blocks with and without change | clearly better with change |
| Is change of the right size? | change seen in hidden blocks per change predicted | butterflies 0.99 ± 0.04, macros 0.97 ± 0.01, searched-for 0.96 ± 0.10, micros 0.95 ± 0.03 |
| Is "standing still" right? | trends in traps that the fit has not seen, minus those of the model | +0.08 ± 0.04 log odds in ten years for macros (0.32 without the schemes) |
| Does a change of observers look like nature? | drop half of the records of the 1990s, ever fewer towards now | trends move by 0.06 at most, raw counts by 0.15 or more |
| Do the maps agree with the best squares? | finds of 2021–26 in the best-searched squares, by latitude | correlation 0.98 in the south, 0.94, 0.81 and 0.84 in the north |
| Do the maps go too far north? | finds since 2015 in 29 well-searched squares north of 720, butterflies and larger moths | 5,279, and 5,586 expected; by species mostly 0.5 to 1.4 of the expected |

(*Log loss* is $-\log$ of the probability that the model gave to what was in fact observed: smaller is better.)

The third test says that the sizes of change are right *at equal effort as the model sees it*. It cannot say that change is nature
and not observers; for that there is only the fourth.

The scripts are in [`experiments/spacetime`](experiments/spacetime), and every tuning with its numbers in the
[diary](experiments/spacetime/DIARY.md) there.

## 14. What to be careful about

- **The maps show records, not presence.** A species that nobody can identify, or that is never reported, looks rare.
- **The level of micros is an assumption** (section 7). Compare micros with each other rather than with zero.
- **Butterflies of forests and bogs**, and all butterflies before 1999, have little steady monitoring behind them.
- **Before 2007 larger moths** still grow a little more in the traps than in the model, so their early change may be too
  small.
- **The north has few observers.** The level of the maps there rests on some tens of well-searched squares. The older
  model still ranks species slightly better there.
- **Sharp borders come out blurred**, as everything is smooth. In the north a map may go some 100 km too far (*Eilema lutarella*).
  Beyond the northernmost finds, where the map is dark ($p > 0.4$) hidden data agree with it, but the pale edge more than 80 km away
  has some 1.5 to 2 times too high a $p$.
- **Local change does not show.** Change is smooth over hundreds of kilometres. A colony lost is not on the map.
- **Rare species are shaky.** With around ten squares or fewer, one new square can change the map a lot.
- **Species with under 50 squares** change by region somewhat more than shown.

## 15. The maps of the books

The map sets in `projects/` (`uv run maps all <map set>`) have no time: all years are pooled. Effort is as in section 4 and the
equal search as in section 9, but the species are fitted one by one:

```math
\log\frac{p_i}{1-p_i} = \beta_0 + s(e_i, n_i) + h_a(E_i) .
```

Here $i$ is a square, with coordinates $e_i$ (east) and $n_i$ (north), and $s$ is a smooth surface of its own for each species,
a *thin plate spline* with 100 basis functions. Its bending is held back by the prior

```math
\log P(s \mid \lambda) = \text{const} - \frac{\lambda}{2} \iint
\left(\frac{\partial^2 s}{\partial e^2}\right)^2
+ 2\left(\frac{\partial^2 s}{\partial e\,\partial n}\right)^2
+ \left(\frac{\partial^2 s}{\partial n^2}\right)^2 \, de\,dn .
```

A large $\lambda$ gives a stiff surface, a small one a flexible surface. With $\mathbf{g}_a$ for the three numbers of $h_a$, all
maps of a set share

```math
\log \lambda_a \sim \mathrm{N}(m, s^2) , \qquad \mathbf{g}_a \sim \mathrm{N}(\boldsymbol\mu, \boldsymbol\Sigma) ,
```

and $m, s, \boldsymbol\mu, \boldsymbol\Sigma$ are found by going round a few times: fit every species with the present values, see
how the results are spread over the species, use that as the new values (*empirical Bayes*, with the EM algorithm). A
common species hardly notices the prior, a rare one leans on it. Each species is fitted with 13 values of $\lambda$, and
the map is the average, weighted by how probable the data are with each (Laplace's approximation) times the prior.

- **Caddisflies** (`trichoptera-2017`): effort is the plain species count. The surface carries on over the sea, so it is faded
  out there, $p = p^{*}(1 - p^{\mathrm{sea}})^{0.7}$, where $p^{\mathrm{sea}}$ is a soft edge fitted to coastal squares whose
  neighbours are all coastal too.
- **`macrolepidoptera-2014`**: effort is counted within groups (butterflies, other macros, pyralids). Most records lack
  the year, so the number of records is used in place of years in section 9. Contours are at one third and two thirds of the way from
  the lowest $p$ to the highest.
- `uv run maps test <map set>` hides a fifth of 50 km blocks at a time and gives the log loss.

Code: [`engine.py`](src/species_maps/engine.py), [`spline.py`](src/species_maps/spline.py),
[`model.py`](src/species_maps/model.py), [`heldout.py`](src/species_maps/heldout.py), [`draw.py`](src/species_maps/draw.py).

Ideas for doing better are in [IDEAS.md](IDEAS.md).
