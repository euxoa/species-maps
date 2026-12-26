"""Which species have a two-year cycle, and where? cycles.py PASS [PATTERN]  ->  data/runs/cycles/<PASS>_<PATTERN>.npz

Each species by square and year, y = recorded or not:

    logit p = f0 + f1 x(s, period) + f2 h(E(s, year)) + common(s, year) + B(s) . w(year) + sign(year) B(s) . q

x       the finished model at the square and period, without effort: map, change, observers (fit_0 of species_maps.spacetime)
h(E)    its effort curve of the species, at the effort of that very year
w(year) good and bad years of the species, a smooth field over the map for each: normal, sd sigma
q       the cycle: sign is +1 in even and -1 in odd years. A smooth field, so it can be local, and opposite in two places. sd tau
common  what the years do to all species of a group alike: weather, and collectors who come in the good years. From the pass before

B has a constant and local surfaces (80 km). For each sigma and tau on a grid: the mode, and the evidence by Laplace's
approximation. rank.py then learns from all species how common each sigma and tau is, which gives the probability of a cycle.

PASS 1 has no common part, and a coarser grid. PASS 2 has it, and leaves species with a likely cycle out of the effort. PATTERN: 2 for the cycle, 4a and
4b for ++-- and +--+, which nature should not have: a placebo with the same number of years on both sides.
"""

import os
import sys
import time

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import polars as pl
from scipy.special import expit

from species_maps import engine
from species_maps.paths import RUNS
from species_maps.spacetime import smooth
from species_maps.spacetime.data import DIR, MERGE, STEP, Y0, observations, shares

OUT = RUNS / "cycles"
YEARS = 36
SIGMA = np.array([0.1, 0.25, 0.5, 0.9, 1.5])
TAU = np.array([0.0, 0.1, 0.25, 0.5, 1.0, 1.8])
LOCAL = (
    ((8, 1.0),),
    40,
)  # kernel in 10 km, and number of local surfaces. Better than 150 or 50 km by the evidence
SHARE = 0.5  # of the variance of a field that is common to the whole country
LEAST = 15  # square-years with the species
SIGNS = {"2": [1, -1], "4a": [1, 1, -1, -1], "4b": [1, -1, -1, 1]}  # from an even year; Y0 is odd


def signs(pattern):
    s = SIGNS[pattern]
    return np.array([s[(Y0 + k) % len(s)] for k in range(YEARS)], float)


def prepare(without=()):
    """Square-years, finds, effort of each by component. without: species that do not count as effort."""
    z = dict(np.load(DIR / "fit_0.npz"))
    d = observations().filter(pl.col("year") >= Y0).with_columns(pl.col("species").replace(MERGE))
    d = d.select("species", "grp", "n", "e", "year").unique()
    sq = pl.DataFrame({"n": z["ne"][:, 0], "e": z["ne"][:, 1]}).cast(pl.Int32).with_row_index("s")
    u = pl.DataFrame({"s": z["us"], "t": z["ut"]}).cast({"s": pl.UInt32, "t": pl.Int32}).with_row_index("u")
    d = d.join(sq, on=["n", "e"]).with_columns(y=pl.col("year") - Y0)
    d = d.with_columns(t=(pl.col("y") // STEP).cast(pl.Int32)).join(u, on=["s", "t"])
    rows = d.group_by("s", "y", "u").len().filter(pl.col("len") >= 2).sort("y", "s").with_row_index("i")
    d = d.join(rows.select("s", "y", "i"), on=["s", "y"])
    share = shares()
    comp = sorted(share["component"].unique())
    c = d.filter(~pl.col("species").is_in(list(without))).join(share, on="grp")
    c = c.group_by("i", "component").agg(pl.col("share").sum()).pivot("component", index="i", values="share")
    E = rows.join(c, on="i", how="left", maintain_order="left").select(comp).fill_null(0).to_numpy()
    d = d.join(pl.DataFrame({"species": z["species"]}).with_row_index("a"), on="species").sort("a", "i")
    a, i = d["a"].to_numpy(), d["i"].to_numpy().astype(np.int64)
    at = np.searchsorted(a, np.arange(len(z["species"]) + 1))
    xy = z["ne"].astype(float)
    B = np.column_stack([np.full(len(xy), SHARE**0.5), (1 - SHARE) ** 0.5 * smooth.root(xy, LOCAL)])
    r = {k: rows[k].to_numpy().astype(np.int64) for k in ("s", "y", "u")}
    return z, r, E, i, at, B, np.isin(z["species"], list(without))


W = {}


def start(without, common, pattern, tau):
    globals()["TAU"] = tau
    z, r, E, i, at, B, out = prepare(without)
    W.update(z=z, r=r, E=E, i=i, at=at, B=B, out=out, common=common, sign=signs(pattern))


def offsets(a):
    """x and h(E) of a species in all square-years."""
    z, r = W["z"], W["r"]
    s, t = r["s"], r["y"] // STEP
    x = z["b"][a] + z["S"][s] @ z["A"][a] + z["own"][t, a] + z["common"][s, t, z["group"][a]]
    x += np.einsum("ij,j->i", z["D"][s, t], z["C"][a]) + z["R"][r["u"]] @ z["U"][a]
    y = np.zeros(len(s))
    y[W["i"][W["at"][a] : W["at"][a + 1]]] = 1
    E = W["E"] @ z["Wa"][a] - y * (z["Wa"][a] ** 2).sum() * (not W["out"][a])
    return x, engine.effort_curve(np.maximum(E, 0.5)) @ z["G"][a], y


def solve(y, X, B, first, sign, off, sigma, tau, f, q, w):
    """Mode by Newton's method; years are eliminated. Returns the parts, the covariance of q and the log evidence."""
    K, T, F = B.shape[1], len(sign), X.shape[1]
    m, P = np.array([0, 1, 1.0]), np.array([0.05, 4, 4.0])
    use = tau > 0
    k0 = F + (K if use else 0)
    P0 = np.diag(np.r_[P, np.full(K, 1 / tau**2) if use else []])
    yr = np.repeat(np.arange(T), np.diff(first))
    Pw = np.eye(K) / sigma**2
    total = lambda f, q, w: X @ f + off + ((w + sign[:, None] * q)[yr] * B).sum(1)

    def value(f, q, w):
        e = total(f, q, w)
        v = (
            (y * e - np.logaddexp(0, e)).sum()
            - 0.5 * ((f - m) ** 2 * P).sum()
            - 0.5 * (w**2).sum() / sigma**2
        )
        return v - (0.5 * (q**2).sum() / tau**2 if use else 0), e

    q = q if use else 0 * q
    v, e = value(f, q, w)
    for it in range(30):
        p = expit(e)
        r, v1 = y - p, p * (1 - p)
        BW, Bv = B * r[:, None], B * v1[:, None]
        cuts = [slice(first[k], first[k + 1]) for k in range(T)]
        BB = np.array([Bv[c].T @ B[c] for c in cuts])
        BX = np.array([Bv[c].T @ X[c] for c in cuts])
        gb = np.array([BW[c].sum(0) for c in cuts])
        H0 = np.zeros((k0, k0))
        H0[:F, :F] = (X * v1[:, None]).T @ X
        g0 = np.r_[X.T @ r - P * (f - m)]
        C = BX
        if use:
            H0[:F, F:] = np.einsum("t,tkf->fk", sign, BX)
            H0[F:, :F] = H0[:F, F:].T
            H0[F:, F:] = BB.sum(0)
            g0 = np.r_[g0, sign @ gb - q / tau**2]
            C = np.concatenate([BX, sign[:, None, None] * BB], 2)
        Hy = BB + Pw
        gy = gb - w / sigma**2
        inv = np.linalg.solve(Hy, np.concatenate([C, gy[..., None]], 2))
        S = H0 + P0 - np.einsum("tki,tkj->ij", C, inv[..., :-1])
        d0 = np.linalg.solve(S, g0 - np.einsum("tki,tk->i", C, inv[..., -1]))
        dw = inv[..., -1] - inv[..., :-1] @ d0
        gain = d0 @ g0 + (dw * gy).sum()
        if gain < 1e-3 and it:
            break
        step = 1.0
        while True:
            f1, w1 = f + step * d0[:F], w + step * dw
            q1 = q + step * d0[F:] if use else q
            new, e1 = value(f1, q1, w1)
            if new >= v - 1e-6 or step < 1e-3:
                break
            step /= 2
        f, q, w, v, e = f1, q1, w1, new, e1
    logdet = np.linalg.slogdet(Hy)[1].sum() + np.linalg.slogdet(S)[1]
    prior = T * K * -2 * np.log(sigma) + (K * -2 * np.log(tau) if use else 0)
    cov = np.linalg.inv(S)[F:, F:] if use else np.zeros((K, K))
    return f, q, w, cov, v + 0.5 * (prior - logdet)


def one(a, y=None, years=(0, YEARS)):
    """Species number a on the whole grid: evidence, q and its covariance; the total field of each year at the best point."""
    x, h, seen = offsets(a)
    y = seen if y is None else y
    keep = (expit(x + h) > 0.002) & (W["r"]["y"] >= years[0]) & (W["r"]["y"] < years[1])
    if y[keep].sum() < LEAST:
        return None
    r = W["r"]
    yr, s = r["y"][keep], r["s"][keep]
    X, B = np.column_stack([np.ones(keep.sum()), x[keep], h[keep]]), W["B"][s]
    off = (W["common"][W["z"]["group"][a], yr] * B).sum(1) if W["common"] is not None else np.zeros(len(yr))
    first, K = np.searchsorted(yr, np.arange(YEARS + 1)), B.shape[1]
    ev = np.zeros((len(SIGMA), len(TAU)))
    qs, covs = np.zeros((*ev.shape, K), np.float32), np.zeros((*ev.shape, K, K), np.float32)
    best, w = -np.inf, np.zeros((YEARS, K))
    f0 = np.array([0, 1, 1.0])
    for i, sigma in enumerate(SIGMA):
        f, q = f0, np.zeros(K)
        for j, tau in enumerate(TAU):
            f, q, w, covs[i, j], ev[i, j] = solve(y[keep], X, B, first, W["sign"], off, sigma, tau, f, q, w)
            qs[i, j] = q
            if ev[i, j] > best:
                best, total, fb, sb = ev[i, j], w + W["sign"][:, None] * q, f, sigma
        f0 = f
    # What the species says of a field common to all, its own good and bad years being noise: information and score by year
    # (from the linearised likelihood at the mode; M = (L^-1 + sigma^2)^-1 for information L).
    p = expit(X @ fb + off + (total[yr] * B).sum(1))
    info, score = np.zeros((YEARS, K, K), np.float32), np.zeros((YEARS, K), np.float32)
    for t in range(YEARS):
        c = slice(first[t], first[t + 1])
        L = (B[c] * (p[c] * (1 - p[c]))[:, None]).T @ B[c]
        T = total[t] + (W["common"][W["z"]["group"][a], t] if W["common"] is not None else 0)
        M = np.linalg.inv(np.eye(K) + sb**2 * L)
        info[t], score[t] = M @ L, M @ (L @ T + B[c].T @ (y[keep][c] - p[c]))
    return ev, qs, covs, total.astype(np.float32), fb, y[keep].sum(), info, score


def common_part(before, out, sd=0.5):
    """What a year does to all species of a group (group x year x surface), from those without a likely cycle."""
    group = np.load(DIR / "fit_0.npz")["group"][before["a"]]
    c = np.zeros((4, *before["score"].shape[1:]))
    for g in range(4):
        i = (group == g) & ~out
        c[g] = np.linalg.solve(
            before["info"][i].sum(0) + np.eye(c.shape[2]) / sd**2, before["score"][i].sum(0)[..., None]
        )[..., 0]
    return c


if __name__ == "__main__":
    number, pattern = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "2"
    tau = TAU if number == "2" else TAU[[0, 3, 5]]
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    without, common = [], None
    if number == "2":
        before = dict(np.load(OUT / "1_2.npz"))
        lr = before["ev"].max((1, 2)) - before["ev"][:, :, 0].max(1)
        without, common = before["species"][lr > 3].tolist(), common_part(before, lr > 3)
        print(len(without), "species left out of the effort;", f"{time.time() - t0:.0f} s", flush=True)
    names = np.load(DIR / "fit_0.npz")["species"]
    todo = range(len(names)) if len(sys.argv) < 4 else range(0, len(names), int(sys.argv[3]))
    with ProcessPoolExecutor(7, initializer=start, initargs=(without, common, pattern, tau)) as pool:
        got = [(a, x) for a, x in zip(todo, pool.map(one, todo, chunksize=4), strict=True) if x is not None]
    keys = "ev", "q", "cov", "total", "f", "finds", "info", "score"
    np.savez(
        OUT / f"{number}_{pattern}.npz",
        a=np.array([a for a, _ in got]),
        species=names[[a for a, _ in got]],
        **{k: np.array([x[i] for _, x in got]) for i, k in enumerate(keys)},
        **({} if common is None else {"common": common}),
    )
    print(number, pattern, len(got), "species", f"{time.time() - t0:.0f} s")
