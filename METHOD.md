# The method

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

For each species separately, the model is a logistic regression with a flexible surface over the map:

```math
\log\frac{p_i}{1-p_i} = \beta_0 + s(e_i, n_i) + k \log E_i , \qquad y_i \sim \mathrm{Bernoulli}(p_i) .
```

It has three parts:

- **The left side** is the log odds, a way of writing a probability so that it can take any value. Odds of 1 mean
  $p = 0.5$, odds of 9 mean $p = 0.9$.
- **The surface $s(e, n)$** says where the species is common and where not, after effort has been accounted for. Its
  shape is not assumed: it is a *spline*, a smooth surface that bends where the data require it.
- **The effort term $k \log E_i$** says how fast the chance of a record grows with effort. The number $k$ is estimated
  for each species.

The effort term is easier to read as odds:

```math
\frac{p_i}{1-p_i} = e^{\beta_0 + s(e_i, n_i)} \times E_i^{\,k} .
```

With $k = 1$, twice the effort doubles the odds. With $k = 2$ it makes them fourfold. In the 2024 maps the median of
$k$ is 2.0, and for 90% of the maps it is between 0.9 and 4.8.

**Example.** Take $k = 2$ and a place where $\beta_0 + s = -6$. The place stays the same and only the effort changes:

| Effort $E$ | 3 | 10 | 30 | 100 |
|---|---|---|---|---|
| Probability of a record $p$ | 0.02 | 0.20 | 0.69 | 0.96 |

So the species is almost surely found in a well-searched square, yet missing it in a poorly searched one is what one
would expect. That is why empty squares with little effort do not pull the map down.

**How smooth?** A surface that bends freely would follow every single record, and a stiff one would miss real borders.
The fit therefore balances two things, the misfit $D$ (the deviance) and the bending of the surface:

```math
\text{minimise} \quad D(\beta_0, s, k) + \lambda \iint
\left(\frac{\partial^2 s}{\partial e^2}\right)^2
+ 2\left(\frac{\partial^2 s}{\partial e\,\partial n}\right)^2
+ \left(\frac{\partial^2 s}{\partial n^2}\right)^2 \, de\,dn .
```

A large $\lambda$ gives a stiff surface, a small one a flexible surface. It is not set by hand: it is estimated from
the data for each species, with restricted maximum likelihood (REML). This kind of model is called a generalised
additive model (GAM), and the surface is a thin plate spline with at most 100 basis functions. In practice the maps
use far fewer: the median is the equivalent of 19 free parameters.

The model is fitted to the squares that have some effort. Species found in fewer than four squares are not modelled.

Code: `fit_occurrence` in [`gam.R`](r/gam.R), using [mgcv](https://cran.r-project.org/package=mgcv).

## 6. As if every square were well searched

The fitted model gives $p$ for any effort we choose. For the map we want the same quality of search everywhere, but
what does that mean as a species count? Not the same number everywhere: even a perfect search finds fewer species in
Lapland than on the south coast.

So the expected species count is itself modelled, as a plane sloping over the country, on the log scale. For each
component $c$:

```math
E_{ic} \sim \mathrm{NegBin}(\mu_{ic}), \qquad \log \mu_{ic} = \alpha_c + \beta_c\, n_i + \gamma_c\, e_i .
```

The negative binomial distribution is for counts that vary much more than pure chance would make them, as these do.
The plane tells how the count changes from place to place in an average square. It is then lifted so that its highest
point equals the best observed square:

```math
E^{*}_{ic} = \Bigl(\max_j E_{jc}\Bigr) \times \frac{\mu_{ic}}{\max_j \mu_{jc}} .
```

The mix for species $a$ is made as in section 4, and the map shows the model at that effort:

```math
E^{*}_i = \sum_c w_{c\,f(a)}\, E^{*}_{ic} , \qquad
\log\frac{p^{*}_i}{1-p^{*}_i} = \beta_0 + s(e_i, n_i) + k \log E^{*}_i .
```

For a butterfly like *Gonepteryx rhamni*, $E^{*}$ runs from 130 in the south to 8 in the far north. The 2014 maps use
a gently curved surface (a small spline) instead of a plane.

**So the shade on a map is $p^{*}$: the probability that the species would have been recorded in the square, had the
square been searched as well as the best ones.** It is not abundance.

Code: `expected_count` in [`gam.R`](r/gam.R), and [`model.py`](src/species_maps/model.py), which puts the pieces
together.

## 7. The sea

Only for the caddisflies. The surface carries on over the sea, where there are no caddisflies, so it is faded out
there. A coastal square is taken as open sea if all its neighbours are coastal squares too. The same kind of spline as
in section 5, without effort, is fitted to these zeros and ones to get a soft edge $p^{\mathrm{sea}}$, and then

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
  adds species. The mapped species is also included in the count itself, which matters only where the count is small.
- **The north is too pale.** The expected species count in section 6 follows average squares, which are searched less in
  the north than in the south. In Lapland the best squares have several times that count, so the maps there show less
  than a well-searched square would have.
- **One smoothness for the whole country.** A sharp border in one place and a gradual one in another cannot both be
  drawn right, so sharp borders come out blurred.
- **Rare species are shaky.** With around ten squares or fewer, one new square can change the map a lot, and $k$ can
  get absurd values.
- **Uncertainty is not shown.** The model could tell how sure it is, but the maps do not.

Ideas for doing better are in [IDEAS.md](IDEAS.md).
