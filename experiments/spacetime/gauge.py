"""The observer gauge: trends corrected for a steady drift of the observers. gauge.py RUN.npz [RUN2.npz ...]

For macros, and for butterflies to 2008, the monitoring schemes tell the drift from change, inside the fit (spacetime.py), and
nothing is left to do here. After 2008 no scheme fixes the common level of butterflies, and the fit lets it slide back to its
mean over time: there most species are taken to be as they were in 2006 to 2008, period by period. For the other micros and for the species that are searched for (schemes.GROUPS) nothing does, and trends are
known only up to q(t) times the slope of the effort curve of each species. We take q to be a straight line in time, one for
each of these groups, chosen so that most of its species stand still (a robust regression of the slopes in time on those
of the effort curves), or its stable species, if species.toml has any.
"""

import sys
import tomllib
from pathlib import Path

import numpy as np

import schemes
from species_maps import engine

KNOWN = tomllib.loads((Path(__file__).parent / "species.toml").read_text())
COMMON = 50  # squares; species with fewer do not take part in choosing the gauge
DECADE = 10 / 3  # periods


def load(f):
    z = dict(np.load(f))
    F = engine.effort_curve(np.array([20.0, 60.0]))
    slope = z["G"] @ (F[1] - F[0]) / np.log(3)  # logit per unit of log effort, species by species
    return z, np.column_stack([slope, z["U"]])


def trend(z, squares=None):
    """Mean change on the logit scale over some squares, period x species, centred over time."""
    squares = np.ones(len(z["ne"]), bool) if squares is None else squares
    x = z["own"] + np.einsum("stj,aj->ta", z["D"][squares], z["C"]) / squares.sum()
    x = x + z["common"][squares].mean(0)[:, z["group"]]
    return x - x.mean(0)


def times(P):
    """Periods as decades from the middle."""
    return (np.arange(P) - (P - 1) / 2) / DECADE


def slopes(X):
    """Straight-line change per decade of each column."""
    t = times(len(X))
    return t @ X / (t @ t)


def robust(G, x, rounds=100):
    """argmin_q sum rho(x - G q), rho = Cauchy with the spread of the residuals as its scale."""
    r = x - np.median(x)
    ridge = 1e-3 * len(x) * (G**2).mean() * np.eye(G.shape[1])
    for _ in range(rounds):
        v = 1 / (1 + (r / (1.4826 * np.median(np.abs(r)) + 1e-9)) ** 2)
        q = np.linalg.solve((G.T * v) @ G + ridge, (G.T * v) @ x)
        r = x - G @ q
    return q


def drift(b, g, stable):
    """Drift per decade, and its standard error (nan without stable species), from slopes in time and of effort curves."""
    q = robust(g, b)
    if not stable.any():
        return q[0], np.nan
    r, g = (b - g @ q)[stable], g[stable]
    rng = np.random.default_rng(0)
    draws = [robust(g[i], r[i])[0] for i in rng.integers(0, len(r), (300, len(r)))]
    return (q + robust(g, r))[0], np.std(draws)


def correction(z, G):
    """What to subtract from the logits: period x species. Also the drift by group and its standard error."""
    if missing := [n for n in KNOWN["stable"] if n not in set(z["species"])]:
        raise ValueError(f"stable species not in the data: {missing}")
    stable, b = np.isin(z["species"], KNOWN["stable"]), slopes(trend(z))
    q, se = np.zeros((2, len(schemes.GROUPS)))
    for k, name in enumerate(schemes.GROUPS):
        i = (z["group"] == k) & (z["sq"] >= COMMON)
        if name not in schemes.COVERED:
            q[k], se[k] = drift(b[i], G[i, :1], stable[i])
    h = np.outer(times(len(z["own"])), G[:, 0] * q[z["group"]])
    X, last = trend(z), 5  # the period 2006 to 2008
    b = z["group"] == schemes.GROUPS.index("butterflies")
    i = b & (z["sq"] >= COMMON)
    for t in range(last + 1, len(X)):
        h[t, b] = G[b, 0] * robust(G[i, :1], (X[t] - X[last])[i])[0]
    return h, q, se


def groups(z):
    return np.array(schemes.GROUPS)[z["group"]]


if __name__ == "__main__":
    for f in sys.argv[1:]:
        z, G = load(f)
        h, q, se = correction(z, G)
        ok, grp = z["sq"] >= COMMON, groups(z)
        raw, new = slopes(trend(z)), slopes(trend(z) - h)
        print(f"\n{f}: {ok.sum()} species, stable list {len(KNOWN['stable'])}")
        for k, name in enumerate(schemes.GROUPS):
            m = ok & (grp == name)
            level = slopes((z["drift"][..., k]).mean(0)[:, None])[0] / np.log(2)
            print(
                f"  {name:12s}{m.sum():4d}  drift in the fit {level:+.2f} doublings of effort per decade, after it {q[k] / np.log(2):+.2f};"
                f" median slope of species {np.median(raw[m]):+.2f}, corrected {np.median(new[m]):+.2f}"
            )
