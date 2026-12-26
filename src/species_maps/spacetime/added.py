"""Species added to finished fits: even and odd years of two-year species, and Leptidea juvernica, which the fits have within
L. sinapis: added_<seed>.npz

Everything shared (maps, change patterns, observers, drift) is kept as fitted, and only what belongs to the species is estimated:
a logistic regression with the priors of fit.py. Records of the schemes are left out. check(): ordinary species again in this way, against
the fits themselves.
"""

from concurrent.futures import ThreadPoolExecutor

import numpy as np
import polars as pl
from scipy.special import expit

from .. import engine
from ..paths import STATIC
from . import schemes, smooth
from .data import DIR, KNOWN, LEAST, MERGE, PERIODS, STEP, Y0, block_weights, load, observations, shares

FEW = 2000.0


def presences(d, u, name, parity=None, first=0):
    x = d.filter(pl.col("species") == name)
    if parity is not None:
        x = x.filter(pl.col("year") % 2 == parity)
    x = x.with_columns(t=(pl.col("year") - Y0) // STEP).select("n", "e", "t").unique()
    y = u.select("n", "e", "t").join(
        x.with_columns(y=1.0), on=["n", "e", "t"], how="left", maintain_order="left"
    )
    return y["y"].fill_null(0).to_numpy(), x.filter(pl.col("t") >= first).select("n", "e").n_unique()


def fit(z, Es, wa, group, y, sq, weight, Lt, change=True, own=None):
    """Loadings of one species, by Newton's method. own: its presences if the counts of effort hold them in other units."""
    us, ut = z["us"], z["ut"]
    E = Es @ wa - (y if own is None else own) * (wa**2).sum()
    F, f = engine.effort_curve(np.maximum(E, 1e-3)), engine.effort_curve(np.array([20.0, 60.0]))
    drift = z["drift"][us, ut, group][:, None] * (f[1] - f[0]) / np.log(3)
    blocks = [np.ones((len(y), 1)), F + drift, z["S"][us], z["R"]]
    prior = [np.r_[1 / 9], 1 / z["G"].var(0), np.full(z["A"].shape[1], 3.0), np.full(z["U"].shape[1], 6.0)]
    if change:
        blocks += [0.7 * Lt[ut], z["D"][us, ut]]
        prior += [np.ones(Lt.shape[1]), np.full(z["C"].shape[1], 3 * (1 + FEW / sq))]
    X, prior = np.column_stack(blocks), np.concatenate(prior)
    mean = np.zeros(X.shape[1])
    mean[0], mean[1:4] = z["b"].mean(), z["G"].mean(0)
    offset, w, c = z["common"][us, ut, group] * change, weight * (E > 1e-6), mean.copy()
    cost = lambda c: (
        (w * (np.logaddexp(0, X @ c + offset) - y * (X @ c + offset))).sum()
        + 0.5 * (prior * (c - mean) ** 2).sum()
    )
    now = cost(c)
    for _ in range(50):
        p = expit(X @ c + offset)
        step = np.linalg.solve(
            (X.T * (w * p * (1 - p))) @ X + np.diag(prior), X.T @ (w * (y - p)) - prior * (c - mean)
        )
        size = 1.0
        while (new := cost(c + size * step)) > now + 1e-9 and size > 1e-4:
            size /= 2
        c, done, now = c + size * step, now - new < 1e-3, new
        if done:
            break
    parts = np.split(c, np.cumsum([b.shape[1] for b in blocks])[:-1])
    out = dict(zip(("b", "G", "A", "U", "own", "C"), parts, strict=False))
    out["b"] = out["b"][0]
    out["own"] = 0.7 * Lt @ out["own"] if change else np.zeros(len(Lt))
    return out | ({} if change else {"C": np.zeros(z["C"].shape[1])})


def jobs(sp):
    """name on the site, name in the records, parity, first period, does it change"""
    known = set(sp["species"])
    two = pl.read_csv(STATIC / "site_species.csv").filter(pl.col("two_year") == 1)["species"]
    out = [(f"{n}_{k}", n, k, 0, True) for n in two if n in known for k in (0, 1)]  # 0: even years
    return out + [(n, n, None, (y - Y0) // STEP, False) for n, y in KNOWN["since"].items()]


class Input:
    def __init__(self):
        self.sq, self.sp, self.u, self.Y, self.Es, self.Wa = load()
        self.group = schemes.group(self.sp, shares())
        self.Lt = smooth.time_root(PERIODS)

    def fits(self, seed, todo):
        """todo: (name, number of the species or of the one it is part of, presences, squares, first period, does it change)"""
        z = dict(np.load(DIR / f"fit_{seed}.npz"))
        weight, ut = block_weights(self.sq, self.u, seed)[self.u["s"].to_numpy()], self.u["t"].to_numpy()

        def one(job):
            _, a, y, n, first, change = job
            w = weight * (ut >= first)
            return fit(z, self.Es, self.Wa[a], self.group[a], y, n, w, self.Lt, change, self.Y[:, a])

        with ThreadPoolExecutor(6) as pool:
            return list(pool.map(one, todo))


def run(seeds) -> None:
    I = Input()
    d = schemes.without(observations(), {})
    at, todo = {n: i for i, n in enumerate(I.sp["species"])}, []
    for name, record, parity, first, change in jobs(I.sp):
        y, n = presences(d, I.u, record, parity, first)
        if n >= LEAST:
            todo.append((name, at[MERGE.get(record, record)], y, n, first, change))
    a = [x[1] for x in todo]
    for seed in seeds:
        fits = I.fits(seed, todo)
        np.savez(
            DIR / f"added_{seed}.npz",
            **{k: np.array([f[k] for f in fits]) for k in ("b", "G", "A", "U", "C")},
            own=np.array([f["own"] for f in fits]).T,
            species=np.array([x[0] for x in todo]),
            sq=np.array([x[3] for x in todo]),
            Wa=I.Wa[a],
            group=I.group[a],
        )
    print(len(todo), "species added", flush=True)


def check(count=60) -> None:
    """Ordinary butterflies and macros in this way, against the first fit: correlations of maps and of changes, sizes."""
    from .change import EARLY, LATE
    from .maps import Maps

    I, M = Input(), Maps([0], add=False)
    n = I.sp["sq"].to_numpy()
    pick = np.random.default_rng(0).permutation(np.flatnonzero((n >= 30) & (I.group < 2)))[:count]
    fits = I.fits(0, [(None, a, I.Y[:, a].astype(float), n[a], 0, True) for a in pick])
    z = M.runs[0].z

    def ends(a):
        p = expit(M.logits(a)[0])
        return p[:, LATE].mean(1), p[:, EARLY].mean(1)

    out = []
    for a, x in zip(pick, fits, strict=True):
        now, then = ends(a)
        for k in ("b", "G", "A", "U", "C"):
            z[k][a] = x[k]
        z["own"][:, a] = x["own"]
        now2, then2 = ends(a)
        c = np.corrcoef(now, now2)[0, 1], np.corrcoef(now - then, now2 - then2)[0, 1]
        out.append([*c, np.log(now2.sum() / now.sum()), np.log(then2.sum() / then.sum())])
    out = np.array(out)
    print(
        "correlation of maps, of changes: median",
        np.median(out[:, :2], 0).round(3),
        "10%",
        np.quantile(out[:, :2], 0.1, 0).round(3),
    )
    print(
        "log area ratio now, in the 1990s: median",
        np.median(out[:, 2:], 0).round(3),
        "sd",
        out[:, 2:].std(0).round(3),
    )
