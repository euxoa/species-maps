"""Are the cycles there where the effort is the same every year? traps.py

The light traps of Nocturna run in good and bad years alike, so collectors who follow the moths cannot make a cycle in them. For
each likely macro: trap-years with the species in even and in odd years, by region, and the odds ratio within places
(Mantel-Haenszel; its error by Robins, Breslow and Greenland), next to that of the model. The traps are a part of the data of the
model too, but a small one. Also all other macros, whose ratios should scatter around one.
"""

import numpy as np
import polars as pl
from rank import REGIONS

from species_maps.paths import OUTPUT
from species_maps.spacetime import data, schemes

sq, sp, *_ = data.load()
z = schemes.rows(sq, sp, schemes.group(sp, data.shares()), data.Y0, data.STEP, data.MERGE)
t = pl.read_csv(OUTPUT / "cycles/2_2.csv")
rows = z["kind"] == 0
s, year, place, Y = z["s"][rows], z["year"][rows], z["place"][rows], z["Y"][rows]
n, e = sq["n"].to_numpy()[s], sq["e"].to_numpy()[s]
names = {x: k for k, x in enumerate(sp["species"])}


def ratio(y, even, place):
    """Log odds ratio of even against odd years within places, and its standard error."""
    R = S = PR = PS = QR = QS = 0.0
    for p in np.unique(place):
        i = place == p
        a, b = (y & even)[i].sum(), (~y & even)[i].sum()
        c, d = (y & ~even)[i].sum(), (~y & ~even)[i].sum()
        m = a + b + c + d
        r, q, P, Q = a * d / m, b * c / m, (a + d) / m, (b + c) / m
        R, S, PR, PS, QR, QS = R + r, S + q, PR + P * r, PS + P * q, QR + Q * r, QS + Q * q
    if not R or not S:
        return (np.inf if R else -np.inf if S else np.nan), np.nan
    return np.log(R / S), np.sqrt(PR / (2 * R * R) + (PS + QR) / (2 * R * S) + QS / (2 * S * S))


even = year % 2 == 0
agree = []
for region, inside in REGIONS.items():
    here = inside(n, e)
    print(
        f"\n{region}: {len(np.unique(place[here]))} traps, {(here & even).sum()} even and {(here & ~even).sum()} odd trap-years"
    )
    other = []
    for x in t.filter(pl.col("group") == "macros").iter_rows(named=True):
        y = Y[here, names[x["species"]]] > 0
        k = (y & even[here]).sum(), (y & ~even[here]).sum()
        if sum(k) < 8:
            continue
        b, se = ratio(y, even[here], place[here])
        if x["p_cycle"] > 0.5 and x[f"{region}: p"] > 0.5:
            says = x[f"{region}: years"]
            agree.append((b > 0) == (says == "even"))
            r = np.exp(abs(b))
            print(
                f"  {x['species']:24s} model {says:4s} {x[f'{region}: ratio']:5.1f}   traps: finds {k[0]:3d} even {k[1]:3d} odd, {'even' if b > 0 else 'odd':4s} {r:5.1f} (se of log {se:.2f})"
            )
        elif x["p_cycle"] < 0.1 and np.isfinite(b) and se < 0.6:
            other.append((b, se))
    o = np.array(other).reshape(-1, 2)
    if len(o) > 5:
        print(
            f"  {len(o)} others: median ratio even/odd {np.exp(np.median(o[:, 0])):.2f}, spread of log beyond its error {np.sqrt(max((o[:, 0] ** 2 - o[:, 1] ** 2).mean(), 0)):.2f}"
        )
print(f"\nphase agrees in {sum(agree)} of {len(agree)}")
