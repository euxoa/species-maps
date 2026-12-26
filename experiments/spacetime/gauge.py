"""What can a drift of the observers hide? gauge.py RUN.npz [RUN2.npz]

The fit does not change if every unit of period t moves by q(t) along the observer factors and each species' curve
by -U[a] . q(t). So trends are known only up to  G[a] . q(t),  G = (slope of the effort curve, U): the gauge.
Here q(t) is chosen so that MOST species stand still, by a robust regression over species in each period, and we ask
how large it is, whether a straight line in time is enough, and whether it is the same in all parts of the country.
"""

import sys
import numpy as np, polars as pl
from species_maps import engine

REG = {"south": (660, 690), "middle": (690, 720), "north": (720, 780)}


def load(f):
    z = dict(np.load(f))
    P = z["D"].shape[1]
    E = np.array([20.0, 60.0])
    F = engine.effort_curve(E)
    slope = z["G"] @ (F[1] - F[0]) / np.log(3)  # logit per unit of log effort, species by species
    return z, P, np.column_stack([slope, z["U"]])


def trend(z, squares):
    """Mean change on the logit scale over the given squares, period x species, centred over time."""
    x = z["own"] + np.einsum("stj,aj->ta", z["D"][squares], z["C"]) / squares.sum()
    return x - x.mean(0)


def robust(G, X, w, c=1.0, rounds=60):
    """argmin_q sum_a w[a] rho(X[t, a] - G[a] . q[t]), rho = Cauchy with the spread of the residuals as scale."""
    q = np.zeros((len(X), G.shape[1]))
    for t, x in enumerate(X):
        r = x - np.median(x)
        for _ in range(rounds):
            s = 1.4826 * np.median(np.abs(r)) + 1e-9
            v = w / (1 + (r / (c * s)) ** 2)
            q[t] = np.linalg.solve(
                (G * v[:, None]).T @ G + 1e-3 * v.sum() * np.eye(G.shape[1]) * (G**2).mean(),
                (G * v[:, None]).T @ x,
            )
            r = x - G @ q[t]
    return q


def straight(q):
    t = np.arange(len(q)) - (len(q) - 1) / 2
    return np.outer(t, t @ q / (t @ t))


if __name__ == "__main__":
    for f in sys.argv[1:]:
        z, P, G = load(f)
        com = z["sq"] >= 50
        g = G[com]
        w = np.ones(com.sum())
        print("\n==", f, "species", com.sum())
        n = z["ne"][:, 0]
        allsq = np.ones(len(n), bool)
        X = trend(z, allsq)[:, com]
        tot = X.var()
        print(
            "sd of trends (logit):",
            X.std().round(2),
            " slope of effort curve: mean",
            g[:, 0].mean().round(2),
            "sd",
            g[:, 0].std().round(2),
        )
        q1 = robust(g[:, :1], X, w)
        q = robust(g, X, w)
        ql = straight(q)
        ls = np.linalg.lstsq(g, X.T, rcond=None)[0].T
        print(
            "share of trend variance inside the gauge at most (least squares):",
            (1 - (X - ls @ g.T).var() / tot).round(3),
        )
        H = {
            "common level, any curve": q1 @ g[:, :1].T,
            "all observer types, straight line": ql @ g.T,
            "all observer types, any curve": q @ g.T,
        }
        end = lambda x: x[-2:].mean(0) - x[:3].mean(0)
        for k, h in H.items():
            a, b = end(X), end(X - h)
            print(
                f"  {k:36s} sd of correction {h.std():.3f}  late-early: correction sd {end(h).std():.2f} mean {end(h).mean():+.2f}; correlation of trends {np.corrcoef(a, b)[0, 1]:.3f}; sign changes among |change|>1: {100 * np.mean(np.sign(a[abs(a) > 1]) != np.sign(b[abs(a) > 1])):.1f}%"
            )
        h = H["all observer types, any curve"]
        print(
            "share of the correction that is a straight line in time:",
            (1 - ((h - straight(h)) ** 2).sum() / (h**2).sum()).round(2),
        )
        print("common level q1(t), in doublings of effort:", (q1[:, 0] / np.log(2)).round(2))
        for r, (lo, hi) in REG.items():
            m = (n >= lo) & (n < hi)
            there = np.isin(np.arange(com.sum()), np.flatnonzero(com[com]))
            q_r = robust(g[:, :1], trend(z, m)[:, com], w)
            print(f"  {r:7s} common level", (q_r[:, 0] / np.log(2)).round(2))
        # what the observers did, as fitted: mean of the observer factors by period
        R = np.array([z["R"][z["ut"] == t].mean(0) for t in range(P)])
        R -= R.mean(0)
        o = R @ g[:, 1:].T
        u, s, vt = np.linalg.svd(o, full_matrices=False)
        print(
            "observer drift as fitted: sd",
            o.std().round(3),
            " axes",
            (s[:4] ** 2 / (s**2).sum()).round(2),
            " straight share",
            (1 - ((o - straight(o)) ** 2).sum() / (o**2).sum()).round(2),
        )
        print("   first axis over time", (u[:, 0] * s[0] / np.sqrt(com.sum())).round(2))
