# Two-year cycles in Finnish Lepidoptera

December 2026. Records 1991–2026 from the Finnish Biodiversity Information Facility (laji.fi), by 10 km square and year.
Code in [`experiments/cycles`](../experiments/cycles). A working report, not reviewed by anyone.

## In short

- We asked of 2,223 species whether they are found more often every other year, and where. **40 do, with a probability over 0.8.**
  28 are the butterflies and macros one would expect, mostly northern. **12 are micros.**
- **Four of the micros are well supported: *Crambus heringiellus*, *C. hamella*, *C. alienellus* and *Dichomeris juniperella*.** All are better in odd
  years. All but *C. hamella*, where it is less clear, alternate in Sweden as well, and two of them in Norway and Estonia, in data we had not used.
- A two-year life cycle has been suggested in print for *C. alienellus* (Lapakko et al. 2026). For the others we have found nothing, but
  have searched only the web.
- **The records show alternating years, not a life cycle.** A two-year development is the natural explanation, but only
  rearing, or larvae of two sizes in the same season, would prove it.
- Of the 38 species our site used to call two-year species, 19 hold; 19 do not, or cannot be tested. One of the latter, *Erebia embla*, we keep by hand.

## The micros

| Species | Finds | P | Good years, strongest region: odds ratio (90%) | Finds odd / even | Neighbouring countries | Our view |
|---|---:|---:|---|---:|---|---|
| *Crambus heringiellus* | 420 | >0.99 | odd, SW Finland: 5.7 (3.8–8.4) | 361 / 74 | odd in Sweden, Estonia, Denmark; **even in Norway** | strong |
| *Dichomeris juniperella* | 321 | 0.98 | odd, SW Finland: 2.6 (1.7–3.9) | 213 / 118 | odd in Sweden, Norway (5.9), Estonia | strong |
| *Crambus hamella* | 374 | >0.99 | odd, SW Finland: 4.5 (2.8–7.1) | 297 / 98 | odd in Sweden, weakly; nothing in Norway (48 records) | strong in Finland |
| *Crambus alienellus* | 611 | >0.99 | odd, NW Lapland: 6.6 (3.6–12) | 391 / 231 | odd in Sweden, 2.1; nothing in Norway (365 records) | strong |
| *Pediasia truncatellus* | 58 | >0.99 | odd, SW Finland: 20 (7–57) | 52 / 16 | **even** in Norway, 3.1 | likely, few finds |
| *Agriphila biarmicus* | 78 | >0.99 | odd, SE Finland: 5.5 (2.8–12) | 62 / 20 | odd in Sweden, 2.0 (42 records) | likely, few finds |
| *Choristoneura albaniana* | 50 | >0.99 | odd, NE Lapland: 17 (5–58) | 41 / 9 | too few | likely, but one area, and one observer has 29% of the finds |
| *Eudonia aequalis* | 57 | 0.98 | odd, east: 9 (3–24) | 56 / 15 | too few | open: half of the finds have no observer, and five observers have 88% of the rest |
| *Phiaris schulziana* | 718 | 0.99 | odd, SW Finland: 3.4 (2.0–6.0) | 479 / 273 | none in Sweden, Norway, Estonia, Denmark | open |
| *Apotomis sauciana* | 232 | 0.97 | odd, east: 3.7 (1.3–10) | 149 / 96 | even in Sweden, 1.9; none in Norway | open |
| *Incurvaria praelatella* | 176 | 0.91 | odd, east: 3.8 (1.0–9) | 123 / 76 | none | weak |
| *Gypsonoma nitidulana* | 199 | 0.90 | odd, SE Lapland: 3.4 (1.0–14) | 111 / 104 | none | weak |

*Finds* are squares and years with the species, as used by the model, which leaves out squares with a single species in the year and places where the species hardly occurs.
*Finds odd / even* are all of them, as plain counts without any model. There is no such tilt in general: all Crambidae together have
33,329 finds in odd and 33,755 in even years, Tortricidae 67,597 and 69,580, Gelechiidae 18,254 and 18,530.

![Finds by year](figures/two-year-years.png)

*Finds of a year for each one expected at that year's effort, with 90% intervals. Orange: odd years, blue: even years. Crambus pascuella is there as
an ordinary species. Sympistis heliophila is a macro.*

### When it began

*C. heringiellus* had no clear rhythm in the 1990s (20 finds in odd, 15 in even years). Since 2001 it has 341 against 59. The model fitted to 1991–2008
alone does not find a cycle in *C. heringiellus*, *C. alienellus*, *D. juniperella* or *Phiaris schulziana*; from 2009–2026 alone it does. For *C. hamella*,
*Agriphila biarmicus*, *Pediasia truncatellus* and *Choristoneura albaniana* both halves show it. Records of micros were few in the 1990s, so we cannot tell whether the cycles began then or only became visible.

### In the neighbouring countries

![Neighbouring countries](figures/two-year-abroad.png)

*Records for 100,000 records of all Lepidoptera in the same year, from GBIF. In some panels the tallest bar goes over the top.*

This is the best evidence we have, as other people made these records and we chose the species before looking. The measure is crude, with no
effort by place: the log of the share of a year against its two neighbours, 1995–2025. To see what chance does, 250 ordinary species of the same
families were treated in the same way (122 to 210 of them had 40 records or more in a country).

- ***C. heringiellus*:** ratio 3.3 in Sweden, 2.8 in Estonia, 2.0 in Denmark, all in odd years. In Sweden every year is on its
  right side of the two years next to it. In Norway the ratio is 2.5 for even years. In none of the four is any ordinary species with about as many records as strong.
- ***D. juniperella*:** 2.9 in Sweden, 5.9 in Norway, 2.5 in Estonia, all odd. In Norway, too, no year is on the wrong side, and again no ordinary species is as strong.
- ***C. alienellus*:** 2.1 in Sweden, odd, with 90% of the years on their right side; 1 of 110 ordinary species is as strong. Nothing in Norway (1.2).
- ***C. hamella*:** 1.8 in Sweden, odd. 2 of 64 ordinary species are as strong, so this alone would not convince.
- The known species come out as they should: *Oeneis jutta* has a ratio over 20 for even years in both Sweden and Norway.

30 likely species were tested in Sweden and 27 in Norway, so one or two "one in 20" results in each country are expected by chance.

### Are they made by a few observers?

Hardly, for the first four. (Counts of this section are of records with an observer named, from a separate download.) *C. heringiellus* has 192 observers, and of the 41 with four finds or more, 38 have more in odd years and one in even years.
For *C. hamella* it is 28 against 2 of 33, *C. alienellus* 29 against 9 of 39, *D. juniperella* 23 against 8 of 38. Without the ten most active observers the ratios stay:
289 / 56, 142 / 43, 223 / 109 and 141 / 74. The finds with a photograph or a specimen show the same: 113 / 16, 56 / 14, 93 / 44 and 26 / 13. So mixed-up identifications
are an unlikely explanation.

## All 40 species

Ratio: odds of a find in good years against bad ones at equal effort. Only regions where a ratio over 2 is more likely than not and the phase is at least 90% certain. South, middle, S and N Lapland
are cut at YKJ 7000, 7300 and 7420, west and east at 3450.

| Species | Group | Finds | P | Good years, by region (odds ratio) |
|---|---|---:|---:|---|
| *Erebia ligea* | butterfly | 9,274 | >0.99 | odd: south W 5, south E 8, middle W 4 |
| *Oeneis jutta* | butterfly | 1,646 | >0.99 | even: south W 29, south E 27, middle W 35, middle E 39, S Lapland W 22, S Lapland E 26, N Lapland W 30, N Lapland E 9 |
| *Pyrgus centaureae* | butterfly | 498 | >0.99 | even: N Lapland W 2; odd: middle W 7, middle E 5, S Lapland W 9, S Lapland E 4 |
| *Arctia lapponica* | macro | 90 | 0.97 | even: N Lapland W 4, N Lapland E 3 |
| *Colostygia turbata* | macro | 35 | >0.99 | odd: N Lapland W 4, N Lapland E 10 |
| *Endromis versicolora* | macro | 2,976 | 0.82 | odd: south E 2 |
| *Eriogaster lanestris* | macro | 520 | >0.99 | even: south W 3, S Lapland W 3, S Lapland E 3, N Lapland W 3, N Lapland E 3 |
| *Lasionycta secedens* | macro | 161 | >0.99 | even: N Lapland W 9; odd: S Lapland E 11 |
| *Lasionycta skraelingia* | macro | 36 | >0.99 | even: N Lapland W 6 |
| *Polia lamuta* | macro | 43 | >0.99 | even: N Lapland W 5, N Lapland E 7 |
| *Polia richardsoni* | macro | 96 | 0.86 | even: N Lapland E 4 |
| *Polia vesperugo* | macro | 38 | >0.99 | even: N Lapland W 6, N Lapland E 15 |
| *Psychophora sabini* | macro | 73 | 0.97 | even: N Lapland E 8 |
| *Sympistis funebris* | macro | 216 | 0.98 | even: N Lapland W 3 |
| *Sympistis heliophila* | macro | 615 | >0.99 | even: N Lapland W 8; odd: S Lapland E 3 |
| *Sympistis lapponica* | macro | 103 | 0.90 | even: N Lapland W 4, N Lapland E 3 |
| *Xestia alpicola* | macro | 1,661 | >0.99 | even: N Lapland W 12; odd: south W 5, south E 9, middle W 6, middle E 8, S Lapland E 10, N Lapland E 2 |
| *Xestia borealis* | macro | 70 | >0.99 | even: N Lapland W 3; odd: N Lapland E 3 |
| *Xestia distensa* | macro | 86 | >0.99 | even: N Lapland W 16; odd: middle E 26, S Lapland E 8 |
| *Xestia gelida* | macro | 174 | >0.99 | even: N Lapland W 15, N Lapland E 3; odd: middle E 23, S Lapland E 6 |
| *Xestia laetabilis* | macro | 81 | >0.99 | even: N Lapland W 28, N Lapland E 4; odd: S Lapland E 8 |
| *Xestia lorezi* | macro | 30 | 0.99 | even: N Lapland W 27, N Lapland E 8 |
| *Xestia quieta* | macro | 29 | 0.93 | even: N Lapland E 4 |
| *Xestia rhaetica* | macro | 422 | >0.99 | even: N Lapland W 4; odd: middle E 11, S Lapland W 41, S Lapland E 20, N Lapland E 9 |
| *Xestia sincera* | macro | 185 | >0.99 | odd: middle E 16, S Lapland E 14, N Lapland W 3, N Lapland E 9 |
| *Xestia speciosa* | macro | 2,392 | >0.99 | even: N Lapland W 5; odd: south W 3, south E 3, middle W 2, S Lapland W 3, S Lapland E 2 |
| *Xestia tecta* | macro | 146 | >0.99 | even: N Lapland W 10; odd: middle E 12, S Lapland E 10 |
| *Yezognophos vittaria* | macro | 1,239 | >0.99 | even: south W 19, middle W 9, N Lapland W 3; odd: middle E 7, S Lapland E 5 |
| *Agriphila biarmicus* | micro | 78 | >0.99 | odd: south W 3, south E 6, middle W 3, middle E 4, S Lapland E 3, N Lapland W 3, N Lapland E 3 |
| *Apotomis sauciana* | micro | 232 | 0.97 | odd: middle E 4, N Lapland W 2, N Lapland E 3 |
| *Choristoneura albaniana* | micro | 50 | >0.99 | odd: N Lapland E 17 |
| *Crambus alienellus* | micro | 611 | >0.99 | odd: middle W 3, middle E 3, S Lapland W 6, S Lapland E 5, N Lapland W 7, N Lapland E 4 |
| *Crambus hamella* | micro | 374 | >0.99 | odd: south W 4, south E 6, middle W 4, middle E 5, S Lapland W 3, S Lapland E 3, N Lapland W 3, N Lapland E 4 |
| *Crambus heringiellus* | micro | 420 | >0.99 | odd: south W 6, south E 6, middle W 3, middle E 3, S Lapland E 3, N Lapland W 4, N Lapland E 4 |
| *Dichomeris juniperella* | micro | 321 | 0.98 | odd: south W 3, south E 2 |
| *Eudonia aequalis* | micro | 57 | 0.98 | odd: middle W 3, middle E 9, S Lapland E 3, N Lapland W 3, N Lapland E 3 |
| *Gypsonoma nitidulana* | micro | 199 | 0.90 | odd: S Lapland E 3, N Lapland W 3, N Lapland E 3 |
| *Incurvaria praelatella* | micro | 176 | 0.91 | odd: middle E 4 |
| *Pediasia truncatellus* | micro | 58 | >0.99 | odd: south W 20, middle E 5, N Lapland E 3 |
| *Phiaris schulziana* | micro | 718 | 0.99 | odd: south W 3, middle E 3, S Lapland E 2 |

![Maps](figures/two-year-maps.png)

*Orange: odd years good, blue: even years good. Grey, pale: the species lives there, but the cycle is weak or uncertain.*

In many northern macros the phase changes over a short distance: even years in north-western Lapland, odd years in the east and south. This is known for *Xestia* since Mikkola
(1976). *Yezognophos vittaria* has several such borders.

## Species we used to call two-year species

The old list of the site came mostly from the books, and was partly guesswork.

- **No cycle in the data (P 0.01 or less), and plenty of finds:** *Aporia crataegi*, *Boloria eunomia*, *B. freija*, *B. frigga*, *Euphydryas maturna*, *Favonius quercus*, *Lasiocampa quercus*,
  *Lycaena phlaeas*, *Trichiura crataegi*. With 100 to 250 finds: *Boloria chariclea*, *B. thore*, *B. titania*, *Lopinga achine*.
- **Too few finds to tell:** *Xestia atrata*, *X. brunneopicta* (under 15), *Apantesis quenseli* (31).
- **Unsure:** ***Erebia embla*** (P 0.78), *Cosmotriche lobulina* (0.60), *Erebia disa* (0.24). *E. embla* just misses the limit but is very likely a true one: it alternates in
  Norway (even, 2.9), Estonia (odd, 3.6) and Sweden (even, 2.4). So it stays on the list of the site, added by hand: 41 species there.

A species can have a two-year life cycle without alternating years, if both broods are equally strong. These species are off the list because their years are alike, not
because we know how they develop.

## How it was done

For each species alone, a logistic regression of finds by square and year:

    logit P(found) = level + map and change of the finished model + effort of the year
                     + what the year did to all species of the group
                     + good and bad years of the species, at random      (smooth over the map, sd sigma)
                     + the cycle: plus in even, minus in odd years       (smooth over the map, sd tau)

- The cycle is a field, so it can be local and change sign. Smoothness over 80 km explained the data better than 150 or 50 km.
- Random good and bad years are essential. Without them any species with a few uneven years would look periodic.
- For each sigma and tau on a grid we computed how well the model explains the data (Laplace's approximation). How common cycles are was
  learnt from all species together, separately for northern ones. **P is the probability that somewhere in its range (a region
  with at least 3% of it) the odds of a find are at least twofold between good and bad years.** That limit is our choice.
- Species with 15 finds or more were tested. Those with a likely cycle do not count as effort for others.

## Checks

| Check | Result |
|---|---|
| **Placebo:** the patterns ++-- and +--+ in place of +-+-, all 2,223 species | 3 of 4,446 over P 0.8 (*Stigmella zelleriella*, *Coleophora pappiferella*, *Elachista eskoi*), against 40 for the true pattern |
| **Light traps** of the Nocturna scheme, run every year alike | same phase in 25 of 26 cases (species by region). Macros only |
| **Halves** 1991–2008 and 2009–2026 fitted apart | same phase in 68 of 69 cases where both are clear |
| **Effort left out** altogether | same phase in all 40 clear cases of northern Lapland; the sizes change |
| **Ordinary macros** after effort is allowed for | odds even / odd 0.92 to 1.03 in all regions, and no spread beyond chance |
| **Planted cycles** in northern Lapland, species with 60 finds or more there | tenfold: found in 67% (west) and 30% (east). 3.3-fold: 0% and 20%. When found, always the right phase |

The three placebo hits have 24, 70 and 29 finds, and all are of families found by looking for mines and cases. No species with 100 finds or more gave a false hit. The
false ones are thus among scarce species. *Pediasia truncatellus*, *Agriphila biarmicus*, *Choristoneura albaniana* and *Eudonia aequalis* are scarce too, and need more evidence than their P suggests.

## Reservations

1. **Alternation is not a life cycle.** Parasitoids or competition between broods keep a two-year species in step, but some other rhythm, of a food plant for instance, might make a one-year
   species alternate. The placebo does not test for this.
2. **Micros have no check at constant effort.** The traps cover macros only. For micros we rely on the species count of the year, the observers and the neighbouring countries.
3. **Collectors.** In Lapland they follow the cycles: more squares are visited in even years in the west and in odd years in the east. The effort of the year removes this for ordinary species. It cannot remove
   people who go for one species, at the right week and place. That would make a cycle look stronger, though it is hard to see how it would create one where there is none.
4. **One trap result disagrees:** *Yezognophos vittaria* in north-western Lapland is even in the model, odd in the traps. A phase border runs through the area.
5. **Absence proves little** for species with few finds in Lapland, as the planted cycles show. Weak and local cycles are missed.
6. **The sizes are rough.** They are odds of a find in a square, not numbers of moths, and strong cycles are pulled towards smaller ones.
7. **Neighbouring countries** were looked at without effort by place, and Norway has few records before 2010. The opposite phase of *C. heringiellus* and *Pediasia truncatellus* there is
   what one expects of separate broods, but it could also hint at chance where the records are few (117 and 75).
8. **Literature.** Only web searches. Handbooks (Palm 1986, *Nordeuropas pyralider*, for one) have not been checked, and a cycle may well be mentioned there.

## Before an article

- Handbooks and national journals: is the cycle of *C. heringiellus*, *C. hamella* or *D. juniperella* known? A 2026 paper on relatives of *D. juniperella* reportedly says that the larva may
  hibernate once or twice; we have seen this only in a search result.
- Old collections, before 1990: did these species alternate then, and in the same phase?
- Larvae: two sizes in one season, or rearing. *D. juniperella* lives in spinnings on juniper, so it should be the easiest.
- Counts of individuals from traps where someone has recorded micros every year.
- Where does *C. heringiellus* change phase between Sweden and Norway?
- The data of the neighbours with effort by place, as here.

## Sources

- Lapakko, A., Mutanen, M., Huemer, P. et al. (2026). [The genome sequence of a crambid moth, *Crambus alienellus*](https://wellcomeopenresearch.org/articles/11-1078/v1). Wellcome Open Research 11: 1078. The life cycle "is likely completed over two years".
- Mikkola, K. (1976). Alternate-year flight of northern *Xestia* species (Lep., Noctuidae) and its adaptive significance. Ann. Entomol. Fenn. 42: 191–199. Not read, known from later papers.
- Mutanen, M., Ovaskainen, O., Várkonyi, G. et al. (2020). [Dynamics of a host–parasitoid interaction clarified by modelling and DNA sequencing](https://pmc.ncbi.nlm.nih.gov/articles/PMC7187309). Ecology Letters. Parasitoids (*Ophion*) behind the cycle of *Xestia*. Known from summaries only.
- Kovács, Z., Huemer, P. et al. (2026). [Two new species of the *Dichomeris juniperella* complex](https://zenodo.org/records/20339571). Nota Lepidopterologica 49: 75–96. Only the abstract seen.
- [*Dichomeris juniperella*](https://gelechiid.co.uk/species/dichomeris-juniperella), Gelechiid Recording Scheme: one brood a year in Britain, no mention of a two-year cycle.
- Records: Finnish Biodiversity Information Facility, December 2026; GBIF.org occurrence counts by year, 26 December 2026.
