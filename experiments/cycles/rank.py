"""How likely is a two-year cycle, where, and how strong? rank.py [RUN]  ->  output/cycles/<RUN>.csv

From the evidence on the grid of cycles.py. The share of species at each strength of cycle and of year-to-year variation is
learnt from all species (EM, empirical Bayes), so that the prior of a cycle is how common they are. Then for each species 4,000
draws of the field d(s) from its posterior: logit p is d higher in even years and d lower in odd ones at equal effort.

By region: ratio = exp(2|d|), the odds of a find in good years against bad ones, with its 90% interval, and the probability
that the ratio is over CLEAR. Region means are over squares, weighted by where the species lives.
"""

import sys

import numpy as np
import polars as pl
from cycles import OUT, SIGMA, TAU, prepare

from species_maps.paths import OUTPUT
from species_maps.spacetime.data import DIR
from species_maps.spacetime.schemes import GROUPS

CLEAR = 2.0  # odds in good years against bad ones
BANDS = {"south": (0, 700), "middle": (700, 730), "S Lapland": (730, 742), "N Lapland": (742, 999)}
REGIONS = {
    f"{name} {side}": lambda n, e, lo=lo, hi=hi, east=side == "E": (n >= lo) & (n < hi) & ((e >= 345) == east)
    for name, (lo, hi) in BANDS.items()
    for side in "WE"
}


def northern(z, species):
    """Is most of the range north of 7000? Cycles are more common there, so these species get a prior of their own."""
    return np.array([(v := lives(z, a))[z["ne"][:, 0] >= 700].sum() / v.sum() > 0.6 for a in species])


def weights(ev, north, rounds=300):
    """Prior of the grid, sigma x tau, learnt from all species, then for northern and other species apart, leaning on that of all
    as if on 20 species. Returns that of each species, and its posterior of the grid."""
    L = np.exp(ev - ev.max((1, 2), keepdims=True))

    def learn(L, base, count):
        w = base
        for _ in range(rounds):
            r = L * w
            w = ((r / r.sum((1, 2), keepdims=True)).sum(0) + count * base) / (len(L) + count)
        return w

    w = learn(L, np.full(ev.shape[1:], 1 / ev[0].size), 0.1)
    out = np.where(north[:, None, None], learn(L[north], w, 20), learn(L[~north], w, 20))
    r = L * out
    return out, r / r.sum((1, 2), keepdims=True)


def lives(z, a):
    """Weight of each square for a species: its map, without effort."""
    x = z["b"][a] + z["S"] @ z["A"][a] + z["own"][:, a].mean()
    x = x - np.quantile(x, 0.99)
    return 1 / (1 + np.exp(-2 * (x + 2)))


def draws(run, k, r, rng, size=4000):
    """q of a species from its posterior, draws x surfaces."""
    pick = rng.choice(r[k].size, size, p=r[k].ravel())
    out = np.zeros((size, run["q"].shape[-1]))
    for g in np.unique(pick):
        i, j = np.unravel_index(g, r[k].shape)
        if TAU[j] > 0:
            m = pick == g
            C = run["cov"][k, i, j].astype(float)
            v, V = np.linalg.eigh((C + C.T) / 2)
            out[m] = (
                run["q"][k, i, j] + rng.normal(size=(m.sum(), len(v))) @ (V * np.sqrt(np.maximum(v, 0))).T
            )
    return out


def table(name):
    run, z, B = dict(np.load(OUT / f"{name}.npz")), dict(np.load(DIR / "fit_0.npz")), prepare()[5]
    north = northern(z, run["a"])
    w, r = weights(run["ev"], north)
    for label, k in ("northern", north), ("other", ~north):
        prior = w[k][0]
        print(
            f"{k.sum()} {label} species; share by tau {prior.sum(0).round(3)}, by sigma {prior.sum(1).round(3)}"
        )
    rng, (n, e), rows = np.random.default_rng(0), z["ne"].T, []
    inside = np.array([f(n, e) for f in REGIONS.values()], float)
    for k, a in enumerate(run["a"]):
        live = inside * lives(z, a)
        q = draws(run, k, r, rng)
        d = q @ (live @ B / live.sum(1, keepdims=True)).T
        row = {"species": run["species"][k], "group": GROUPS[z["group"][a]], "finds": int(run["finds"][k])}
        there = live.sum(1) / live.sum()
        clear = (np.abs(d) > np.log(CLEAR) / 2) & (there > 0.03)
        row |= {"p_cycle": clear.any(1).mean(), "sigma": SIGMA @ r[k].sum(1)}
        for i, region in enumerate(REGIONS):
            m = np.median(d[:, i])
            lo, hi = np.exp(2 * np.sign(m) * np.quantile(d[:, i], [0.05, 0.95]))[:: 1 if m >= 0 else -1]
            row |= {f"{region}: here": there[i], f"{region}: years": "even" if m > 0 else "odd"}
            row |= {f"{region}: ratio": np.exp(2 * abs(m)), f"{region}: low": lo, f"{region}: high": hi}
            row |= {f"{region}: p": clear[:, i].mean()}
            row |= {f"{region}: p_even": (d[:, i] > 0).mean()}
        rows.append(row)
    return pl.DataFrame(rows).sort("p_cycle", descending=True)


def brief(t):
    """One line for a species: regions where it lives and a cycle is likely."""
    for x in t.iter_rows(named=True):
        s = f"{x['species']:28s}{x['group']:12s}{x['finds']:6d}  P {x['p_cycle']:.2f} "
        for g in REGIONS:
            if x[f"{g}: here"] > 0.03 and x[f"{g}: p"] > 0.5:
                s += f"  {g} {x[f'{g}: years']} {x[f'{g}: ratio']:.0f} ({x[f'{g}: low']:.0f}-{x[f'{g}: high']:.0f})"
        print(s)


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "2_2"
    t = table(name)
    (OUTPUT / "cycles").mkdir(parents=True, exist_ok=True)
    t.with_columns(pl.col(pl.Float64).round(3)).write_csv(OUTPUT / f"cycles/{name}.csv")
    print({p: t.filter(pl.col("p_cycle") > p).height for p in (0.5, 0.8, 0.95)}, "of", len(t))
    brief(t.filter(pl.col("p_cycle") > 0.5))
