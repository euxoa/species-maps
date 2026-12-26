"""Is the model's zero right? Trends that are left in places of the monitoring schemes after the model's change.

    check_zero.py lamD,scale,common,steady ...  fits without the traps and forms of a third of the 50 km blocks, three times
    check_zero.py FIT.npz ...     finished fits (data/runs/spacetime/); those have seen the places

Each species gets a logistic regression in the scheme: place (ridge), log effort, time, and as an offset the change that the
model predicts there. The slope in time is what the model misses, in logits per decade: its median over species should be 0 in
every group, region and time (then observers do not pass for nature), and its spread small. For comparison without the offset.
"""

import sys

import numpy as np
import torch

from species_maps.spacetime import data, fit, gauge, schemes, smooth

loaded = data.load()
sq, sp = loaded[:2]
T = fit.tensors(loaded)
z = schemes.rows(sq, sp, T["group"].cpu().numpy(), data.Y0, data.STEP, data.MERGE)
third = data.blocks(sq)[z["s"]] % 3
N, E = sq["n"].to_numpy()[z["s"]], sq["e"].to_numpy()[z["s"]]


def left(rows, X, d):
    """Slope in time per species, given the offset d, its variance, and the error of the common slope from good and bad
    years, which all species share."""
    t, h = (z["year"][rows] - z["year"][rows].mean()) / 10, z["h"][rows]
    P = np.unique(z["place"][rows], return_inverse=True)[1]
    D = np.column_stack([np.ones(len(t)), t, h - h.mean()])
    prior, own = np.array([1e-4, 0.05, 0.25]), 0.15  # precision of the common terms, and of the places
    order = np.argsort(P, kind="stable")
    first = np.flatnonzero(np.r_[True, np.diff(P[order]) > 0])
    by = lambda x: np.add.reduceat(x[order], first, 0)  # sums over places
    c, g = np.zeros((X.shape[1], 3)), np.zeros((P.max() + 1, X.shape[1]))
    for _ in range(12):
        p = 1 / (1 + np.exp(-np.clip(D @ c.T + g[P] + d, -15, 15)))
        w = p * (1 - p)
        q = by(w) + own  # places x species; the places are eliminated from the Newton step
        B = by(w[..., None] * D[:, None])  # places x species x 3
        H = np.einsum("ij,ia,ik->ajk", D, w, D, optimize=True) + np.diag(prior)
        H -= np.einsum("paj,pa,pak->ajk", B, 1 / q, B, optimize=True)
        r, rp = (X - p).T @ D - c * prior, by(X - p) - own * g
        dc = np.linalg.solve(H, (r - np.einsum("paj,pa->aj", B, rp / q))[..., None])[..., 0]
        g += np.clip((rp - np.einsum("paj,aj->pa", B, dc)) / q, -3, 3)
        c += np.clip(dc, -3, 3)
    y = np.unique(t, return_inverse=True)[1]
    dev = np.array([(X - p)[y == k].sum() / w[y == k].sum() for k in range(y.max() + 1)])
    n, at = np.bincount(y), np.unique(t)
    year = dev.std(ddof=2) * np.sqrt((n**2 * at**2).sum()) / (n * at**2).sum()
    return c[:, 1], np.linalg.inv(H)[:, 1, 1], year


def report(name, d):
    """d: change predicted, rows x species."""
    print(name, flush=True)
    late = z["year"] > 2006
    south = N < 690
    sets = {
        "all": late | True,
        "to 2006": ~late,
        "from 2007": late,
        "south-west": south & (E < 335),
        "south-east": south & (E >= 335),
        "north": ~south,
    }
    for kind, scheme in enumerate(schemes.KINDS):
        for label, where in sets.items():
            r = np.flatnonzero((z["kind"] == kind) & where)
            years = np.unique(np.column_stack([z["place"][r], z["year"][r]]), axis=0)[:, 0]
            good = np.flatnonzero(np.bincount(years) >= 5)  # places with five years or more
            r = r[np.isin(z["place"][r], good)]
            if len(good) < 8:
                continue
            a = np.flatnonzero(z["M"][r[0]] & (z["Y"][r].sum(0) >= 20) & (z["Y"][r].mean(0) < 0.97))
            X = z["Y"][np.ix_(r, a)].astype(float)
            (b0, v0, _), (b, v, year) = left(r, X, 0 * X), left(r, X, d[np.ix_(r, a)])
            true = lambda b, v: np.sqrt(max(np.median((b - np.median(b)) ** 2) / 0.455 - np.median(v), 0))
            se = np.hypot(1.25 * b.std() / np.sqrt(len(b)), year)
            print(
                f"  {scheme:10s}{label:11s}{len(good):4d} places {len(a):4d} species  left {np.median(b):+.2f}±{se:.2f},"
                f" spread {true(b, v):.2f}   without model {np.median(b0):+.2f}, spread {true(b0, v0):.2f}",
                flush=True,
            )


for x in sys.argv[1:]:
    if x.endswith(".npz"):
        r, G = gauge.load(x)
        assert (r["species"] == sp["species"].to_numpy()).all()
        at = {tuple(k): i for i, k in enumerate(r["ne"])}
        s = np.array([at.get((n, e), 0) for n, e in zip(N, E, strict=True)])
        d = (
            r["common"][s, z["t"]][:, r["group"]]
            + r["own"][z["t"]]
            + np.einsum("ij,aj->ia", r["D"][s, z["t"]], r["C"])
            - gauge.correction(r, G)[0][z["t"]]
        )
    else:
        d = np.zeros(z["Y"].shape, np.float32)
        lamD, scale, common, steady = map(float, x.split(","))
        schemes.STEADY[1] = bool(steady)
        T["Lt"] = torch.tensor(smooth.time_root(data.PERIODS, scale), device=fit.dev)
        for k in range(3):
            keep = torch.tensor(third != k, device=fit.dev)
            part = T | {"scheme": {n: v[keep] for n, v in T["scheme"].items()}}
            m = fit.train(part, lamD=lamD, common=common, seed=k)
            with torch.no_grad():
                for i in np.array_split(np.flatnonzero(third == k), 4):
                    s, t = (torch.tensor(z[c][i].astype(np.int64), device=fit.dev) for c in ("s", "t"))
                    d[i] = sum(m.nature(s, t)).cpu().numpy()
    report(x.split("/")[-1], d)
