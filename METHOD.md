# The method

> **This describes the earlier maps.** Since 26 December 2026 the web site uses a new model, which follows all species together
> through 1991–2026 and shows change. It is outlined in [IDEAS.md](IDEAS.md) ("Smooth decomposition of the records"), with its tests in the
> [diary](experiments/spacetime/DIARY.md). This text will be rewritten for it.

How the maps are made, step by step, with the formulas. The code is short, and each section names the file that does
the work. Examples are from the map set `lepidoptera-2024`: records of Finnish Lepidoptera in 2000–2023.

## 1. The problem

The data are records: someone saw species A in square B in year C. A square is 10 × 10 km. Nobody planned where to
look, so the records tell about observers as much as about species. Of the 3,422 squares with any records, half have
35 species or fewer, while the best one has 1,703.

If a common species is missing from a square with 1,703 species, it is probably not there. If it is missing from a
square with five species, that means next to nothing. The method puts this into numbers: it estimates how the chance
of a species being recorded depends on **where** the square is and on **how well it has been searched**. Then it draws
the map as if every square had been searched well.

## 2. Notation

| Symbol | Meaning |
|---|---|
| $i$ | a square, with coordinates $e_i$ (east) and $n_i$ (north) in units of 10 km |
| $a$ | the species being mapped |
| $y_{i}$ | 1 if species $a$ has been recorded in square $i$ at least once in the years used, otherwise 0 |
| $f(a)$ | the family of species $a$ |
| $c$ | an effort component, 1 to 3 (section 4) |
| $w_{cf}$ | the share of family $f$ that belongs to component $c$ |
| $E_i$ | search effort in square $i$, as it matters for species $a$ |
| $h_a(E)$ | how the chance of a record grows with effort, for species $a$ (section 5) |
| $p_i$ | the probability that species $a$ gets recorded in square $i$ |

All years are pooled, and so are the records: ten records of a species in a square count the same as one.

## 3. Search effort: count the species

Hours spent in the field are not known, but there is a good substitute: the number of species recorded in the square.
The more a square has been searched, the longer its list. In the simplest case,

```math
E_i = \text{number of species recorded in square } i .
```

The caddisfly maps use exactly this. The 2014 maps do too, but count within groups (butterflies, other
macrolepidoptera, pyralids), because the groups have different observers.

The mapped species itself is left out of the count. Otherwise every square where it has been seen would look a little
better searched just because of that.

## 4. Several kinds of effort (LDA)

With all Lepidoptera together, one count is not enough. A square can be well known to butterfly watchers but never
have had a light trap in it. Its butterfly list is long, and the lack of noctuid moths there means nothing. So we need
an effort for each *kind* of searching, and we have to find out from the data what the kinds are.

**The idea.** Latent Dirichlet allocation (LDA) was invented for sorting texts by topic. It looks at which words occur
together: *goal*, *match* and *referee* in some texts, *bank*, *loan* and *interest* in others. From nothing but word
counts it finds the topics, how much of each topic is in each text, and which words belong to each topic. A text can
mix topics, and a word can belong to several.

Here a square is a text and each record is a word. The word is the family of the species.

| Texts | Here |
|---|---|
| text | square |
| word | family of the recorded species |
| topic | a kind of searching, "component" below |

**The model.** LDA assumes that each record came about in two steps: first a component was drawn from the square's own
mixture, then a family from that component's list. With $\theta_i$ for the mixture of square $i$ and $\varphi_c$ for
the families of component $c$:

```math
\theta_i \sim \mathrm{Dirichlet}(1), \qquad \varphi_c \sim \mathrm{Dirichlet}(0.01),
```

```math
P(\text{a record in square } i \text{ is of family } f) = \sum_{c=1}^{3} \theta_{ic}\,\varphi_{cf} .
```

The Dirichlet distributions are the priors for the proportions. The value 1 lets a square have any mixture, and 0.01
pushes each component towards a few families. The input is a table of the number of records by square and family; this
is the only place where the number of records matters.

**What is used of the result.** For each family, how it divides between the components. If $N_{cf}$ is the number of
records of family $f$ that the fitted model assigns to component $c$ (plus the small prior), then

```math
w_{cf} = \frac{N_{cf}}{\sum_{c'} N_{c'f}} , \qquad \sum_c w_{cf} = 1 .
```

Nobody told the model about moths and butterflies, but this is what it found:

| Family | $w_1$ | $w_2$ | $w_3$ |
|---|---|---|---|
| Noctuidae | 0.94 | 0.00 | 0.06 |
| Notodontidae | 1.00 | 0.00 | 0.00 |
| Geometridae | 0.79 | 0.12 | 0.09 |
| Nymphalidae | 0.03 | 0.96 | 0.01 |
| Lycaenidae | 0.00 | 1.00 | 0.00 |
| Crambidae | 0.04 | 0.00 | 0.96 |
| Tortricidae | 0.00 | 0.00 | 1.00 |

Component 1 is mostly the larger moths that come to light, component 2 is butterflies and other species seen by day,
and component 3 is the small moths that need a specialist. These names are our reading; to the model they are just
numbers.

**From shares to effort.** First, a species count for each component, where every species counts by the shares of its
family. With $S_i$ for the set of species recorded in square $i$:

```math
E_{ic} = \sum_{b \in S_i} w_{c\,f(b)} .
```

Then the effort behind species $a$ is a mix of these, by the shares of its own family:

```math
E_i = \sum_c w_{c\,f(a)}\,E_{ic} .
```

In other words, $E_i$ is still a species count, but each species on the list counts by how similar its family is to
that of $a$. When a noctuid is mapped, another noctuid counts as 0.88 of a species, a geometrid as 0.75, a tortricid
as 0.06 and a lycaenid as nothing.

Code: [`effort.py`](src/species_maps/effort.py).

## 5. Where the species is found

For each species separately, the model is a logistic regression with a flexible surface over the map and a flexible
curve for effort:

```math
\log\frac{p_i}{1-p_i} = \beta_0 + s(e_i, n_i) + h_a(E_i) , \qquad y_i \sim \mathrm{Bernoulli}(p_i) .
```

It has three parts:

- **The left side** is the log odds, a way of writing a probability so that it can take any value. Odds of 1 mean
  $p = 0.5$, odds of 9 mean $p = 0.9$.
- **The surface $s(e, n)$** says where the species is common and where not, after effort has been accounted for. Its
  shape is not assumed: it is a *spline*, a smooth surface that bends where the data require it.
- **The effort curve $h_a(E)$** says how the chance of a record grows with effort. It is a natural cubic spline of
  $\log E$ with knots at 1, 10, 60 and 300 species, so it has three coefficients for each species.

**Example.** This is the average curve of the 2024 maps, in a place where the species has $p = 0.01$ at $E = 3$. The
place stays the same and only the effort changes:

| Effort $E$ | 3 | 10 | 30 | 100 | 300 |
|---|---|---|---|---|---|
| Probability of a record $p$ | 0.01 | 0.03 | 0.10 | 0.61 | 0.98 |

So the species is almost surely found in a well-searched square, yet missing it in a poorly searched one is what one
would expect. That is why empty squares with little effort do not pull the map down. When effort is small, doubling it
about doubles the odds; between 80 and 300 species doubling it makes them about sevenfold.

**How smooth?** A surface that bends freely would follow every single record, and a stiff one would miss real borders.
The bending is held back by a prior, which says that surfaces with much bending are improbable:

```math
\log P(s \mid \lambda) = \text{const} - \frac{\lambda}{2} \iint
\left(\frac{\partial^2 s}{\partial e^2}\right)^2
+ 2\left(\frac{\partial^2 s}{\partial e\,\partial n}\right)^2
+ \left(\frac{\partial^2 s}{\partial n^2}\right)^2 \, de\,dn .
```

A large $\lambda$ gives a stiff surface, a small one a flexible surface. This is a thin plate spline, here with 100
basis functions.

**Learning from the other species.** With a few squares, neither $\lambda$ nor the effort curve can be estimated from
the species' own data. Left alone, the model then explains the records perfectly with absurd values. But we know what is
usual for the other species, and that is used as a prior. If $\mathbf{g}_a$ has the three coefficients of $h_a$,

```math
\log \lambda_a \sim \mathrm{N}(m, s^2) , \qquad \mathbf{g}_a \sim \mathrm{N}(\boldsymbol\mu, \boldsymbol\Sigma) .
```

The numbers $m, s, \boldsymbol\mu, \boldsymbol\Sigma$ are common to all maps of a set. They are found by going round a
few times: fit every species with the present values, see how the results are spread over the species (with their
uncertainties), use that as the new values. This is called empirical Bayes, with the EM algorithm. A common species
hardly notices the prior, a rare one leans on it.

**The answer for one species.** The model is fitted with 13 values of $\lambda$. Each gets a weight: how probable the
data are with it (by Laplace's approximation), times the prior. The probability on the map is the weighted average.

The model is fitted to the squares that have some effort. Species found in fewer than four of them are not modelled.

Code: [`engine.py`](src/species_maps/engine.py), and [`spline.py`](src/species_maps/spline.py) for the surface.

## 6. As if every square were well searched

The fitted model gives $p$ for any effort we choose. For the map we want the same quality of search everywhere, but
what does that mean as a species count? Not the same number everywhere: even a perfect search finds fewer species in
Lapland than on the south coast.

So we need to know how many species a well-searched square has in each part of the country. Squares where the search
is nearly complete tell that. They are recognised from repetition: if almost all species of a square have been seen in
many years, there is little left to find, but if many have been seen in one year only, there must be many more not seen
at all. With $f_1$ species seen in exactly one year and $f_2$ in exactly two, the full number is estimated as

```math
\hat S_{ic} = E_{ic} + \frac{f_1^2}{2 f_2} .
```

This is the Chao2 estimator. (Species count by their shares, as in section 4. The 2014 data mostly lack years, so there
the number of records is used instead.) A list is taken as nearly complete if $E_{ic} > 0.75\,\hat S_{ic}$, and if it is
not a short one, that is, it has over twice the median count. A plane on the log scale is fitted to these squares:

```math
\log E^{*}_{ic} = \alpha_c + \beta_c\, n_i + \gamma_c\, e_i .
```

The mix for species $a$ is made as in section 4, and the map shows the model at that effort:

```math
E^{*}_i = \sum_c w_{c\,f(a)}\, E^{*}_{ic} , \qquad
\log\frac{p^{*}_i}{1-p^{*}_i} = \beta_0 + s(e_i, n_i) + h_a(E^{*}_i) .
```

For a butterfly like *Gonepteryx rhamni*, $E^{*}$ runs from 87 in the south to 33 in the far north.

**So the shade on a map is $p^{*}$: the probability that the species would have been recorded in the square, had the
square been searched nearly completely.** It is not abundance.

Code: `full_lists` in [`effort.py`](src/species_maps/effort.py), and [`model.py`](src/species_maps/model.py), which puts
the pieces together.

## 7. The sea

Only for the caddisflies. The surface carries on over the sea, where there are no caddisflies, so it is faded out
there. A coastal square is taken as open sea if all its neighbours are coastal squares too. The same kind of spline as
in section 5, without effort and priors from other species, is fitted to these zeros and ones to get a soft edge $p^{\mathrm{sea}}$, and then

```math
p^{\mathrm{map}}_i = p^{*}_i \,(1 - p^{\mathrm{sea}}_i)^{0.7} .
```

The power 0.7 was chosen by eye. Code: `sea_squares` in [`grid.py`](src/species_maps/grid.py).

## 8. Drawing

- **Shade.** From almost white at $p = 0$ to dark green at $p = 1$, in proportion to $p^{0.8}$, which brings out the
  low probabilities a little. The scale is the same for all species.
- **Dots.** Observations the model did not expect: squares where the species has been recorded although $p < 0.2$. At
  most 12 are drawn, the least expected first.
- **Only dots.** Species found in fewer than four squares get no shading, just a dot for each square. The same goes
  for a few caddisflies with four or five squares.
- **Contours** in the 2014 maps are at one third and two thirds of the way from the lowest $p$ to the highest.
- **Two-year species.** Some northern species fly mainly in even or in odd years. They also get maps from even years
  only and from odd years only. The effort is that of all years.

Code: [`draw.py`](src/species_maps/draw.py).

## 9. What to be careful about

- **The maps show records, not presence.** A species that nobody can identify, or that is never reported, looks rare.
- **All years are one.** A species that has spread looks as if it had always been where it is now, and one that has
  disappeared may still be shown.
- **Species count is an imperfect measure of effort.** It levels off: in a well-known square, more searching hardly
  adds species.
- **Well-searched squares are few in the north.** The level of the maps there rests on some tens of squares, for the
  difficult families on a handful.
- **The best squares have more.** In the south, the ten best squares of a zone have even more species than the maps
  assume, so there the maps show a little less than has been found in them.
- **One smoothness for the whole country.** A sharp border in one place and a gradual one in another cannot both be
  drawn right, so sharp borders come out blurred.
- **Rare species are shaky.** With around ten squares or fewer, one new square can change the map a lot.
- **Uncertainty is not shown.** The model could tell how sure it is, but the maps do not.

## 10. Does it work?

A model can be tested by hiding a part of the data. The country is cut into blocks of 50 × 50 km, a fifth of the blocks
is left out, the model is fitted to the rest and predicts the squares left out, at the effort they have had. This is
done five times, so that each square is left out once. The measure is the log loss, $-\log$ of the probability that the
model gave to what was in fact observed, summed over squares. `uv run maps test <map set>` does it.

Against the earlier model, which had $k \log E$ for effort and no priors:

| Squares with the species | Earlier | Now |
|---|---|---|
| at most 15 | 38.1 | 32.1 |
| 16–50 | 91.9 | 84.2 |
| 51–150 | 223.4 | 220.3 |
| 151–500 | 489.0 | 479.2 |
| over 500 | 1032.7 | 1002.2 |

(Mean over species in `lepidoptera-2026`; smaller is better. 89% of the species improve.)

This does not test $E^{*}$, the level that maps are drawn for. For that, compare the maps with the ten best-searched
squares of each zone. In species with over 100 squares, the share of these squares where the species has been found, and
the mean of the map in the same squares:

| Northing, km | Found | Earlier | Now |
|---|---|---|---|
| 6600–6800 | 0.90 | 0.79 | 0.80 |
| 6800–7000 | 0.83 | 0.60 | 0.72 |
| 7000–7200 | 0.57 | 0.36 | 0.51 |
| 7200–7400 | 0.47 | 0.23 | 0.39 |
| 7400–7600 | 0.22 | 0.12 | 0.25 |
| 7600– | 0.16 | 0.05 | 0.15 |

Code: [`heldout.py`](src/species_maps/heldout.py).

Ideas for doing better are in [IDEAS.md](IDEAS.md).
