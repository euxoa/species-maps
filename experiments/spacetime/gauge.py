"""The observer gauge: trends corrected for a steady drift of the observers. gauge.py RUN.npz [RUN2.npz ...]

The fit does not change if all units of period t move by q(t) along the observer factors and the curve of each species
by -U[a] . q(t). So trends are known only up to G[a] . q(t), with G = (slope of the effort curve, U). We take q to be a
straight line in time: a curve does hardly better. Its slope is chosen so that most species stand still (a robust
regression of the slopes on G). Stable species from species.toml, if any, then set the common level.

Only the common level, the first column of G, is corrected. The observer factors of the fit already take up drifts that
concern some species only (planted.py), and correcting along them as well made two runs less alike.
"""

import sys
import tomllib
from pathlib import Path

import numpy as np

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


def drift(b, G, common, stable=None, types=False):
    """Drift per decade along the gauge, and the standard error of its common level (nan without stable species).

    With types, along the observer factors too, and not only along the common level."""
    q = np.zeros(G.shape[1])
    use = slice(None) if types else slice(0, 1)
    q[use] = robust(G[common][:, use], b[common])
    if stable is None or not len(stable):
        return q, np.nan
    r, g = (b - G @ q)[stable], G[stable, :1]
    rng = np.random.default_rng(0)
    draws = [robust(g[i], r[i])[0] for i in rng.integers(0, len(r), (300, len(r)))]
    q[0] += robust(g, r)[0]
    return q, np.std(draws)


def correction(z, G, types=False):
    """What to subtract from the logits: period x species. Also q and its standard error."""
    ix = {n: i for i, n in enumerate(z["species"])}
    if missing := [n for n in KNOWN["stable"] if n not in ix]:
        raise ValueError(f"stable species not in the data: {missing}")
    stable = np.array([ix[n] for n in KNOWN["stable"]], int)
    q, se = drift(slopes(trend(z)), G, z["sq"] >= COMMON, stable, types)
    return np.outer(times(z["own"].shape[0]), G @ q), q, se


def groups(z):
    return np.array(["night macros", "day fliers", "micros"])[z["Wa"].argmax(1)]


if __name__ == "__main__":
    for f in sys.argv[1:]:
        z, G = load(f)
        h, q, se = correction(z, G)
        ok, grp = z["sq"] >= COMMON, groups(z)
        raw, new = slopes(trend(z)), slopes(trend(z) - h)
        print(f"\n{f}: {ok.sum()} species, stable list {len(KNOWN['stable'])}, level se {se:.2f}")
        print(f"  common drift {q[0] / np.log(2):+.3f} doublings of effort per decade")
        for g in np.unique(grp):
            m = ok & (grp == g)
            print(
                f"  {g:13s} median slope per decade: raw {np.median(raw[m]):+.2f}, corrected {np.median(new[m]):+.2f}"
            )
        print(f"  correlation of raw and corrected slopes {np.corrcoef(raw[ok], new[ok])[0, 1]:.3f}")
