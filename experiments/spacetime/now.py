"""The state of each species by period, from the bootstrap runs, on all squares of the site: now.py -> data/runs/spacetime_now.npz

Logits are averaged over the runs; sd is that of the logit difference between 2021-26 and 1991-99.
"""

import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.special import expit
import polars as pl
from fields import ROOT, SEARCH, boots, full_lists, observers

from species_maps import engine, grid

EARLY, LATE = slice(0, 3), slice(10, 12)


def matern(x, y, scales):
    r = np.sqrt(((x[:, None] - y[None]) ** 2).sum(-1))
    K = sum(v * (1 + np.sqrt(3) * r / l) * np.exp(-np.sqrt(3) * r / l) for l, v in scales)
    return K / sum(v for _, v in scales)


def extension(new, old, scales, rank, constant=False):
    """Matrix that carries a surface of gp_root(old, scales, rank), perhaps plus a constant, to other squares."""
    w, V = np.linalg.eigh(matern(old, old, scales))
    w, V = w[-rank:], V[:, -rank:]
    L, far = V * np.sqrt(w), matern(new, old, scales) @ V / np.sqrt(w)
    if constant:
        L, far = (np.column_stack([np.ones(len(x)), x]) for x in (L, far))
    return far @ np.linalg.pinv(L)


def add(run, seed):
    """The species of extra.py, to the end of a run. The gauge has nothing to correct in their groups."""
    if not (f := ROOT / f"data/runs/spacetime_extra_{seed}.npz").exists():
        return
    x, z = np.load(f), run.z
    for k in ("b", "G", "A", "U", "C", "Wa", "sq", "group", "species"):
        z[k] = np.concatenate([z[k], x[k]])
    z["own"] = np.column_stack([z["own"], x["own"]])
    run.drift = np.column_stack([run.drift, np.zeros((len(run.drift), len(x["b"])))])
    run.names, run.sq = z["species"], z["sq"]


class Now:
    def __init__(self, files):
        self.runs = boots(files)
        for k, r in enumerate(self.runs):
            add(r, k)
        r = self.runs[0]
        d = pl.DataFrame({"n": r.ne[:, 0], "e": r.ne[:, 1]}).cast(pl.Int32)
        self.ne = grid.prediction_squares(d).to_numpy()
        new, old = self.ne.astype(float), r.ne.astype(float)
        X = extension(new, old, ((30, 1.0), (10, 0.3)), 300)
        Y = extension(new, old, ((25, 1.0),), 80, constant=True)
        far = lambda z: np.einsum("no,o...->n...", Y, z)
        self.S = [X @ q.z["S"] for q in self.runs]
        self.D = [far(q.z["D"]) for q in self.runs]
        self.common = [far(q.z["common"]) for q in self.runs]
        self.lists = full_lists(self.ne)
        self.rough = [observers(q.z, self.ne) for q in self.runs]

    def logits(self, a, search=SEARCH):
        """run x square x period"""
        out = []
        for r, S, D, C, R in zip(self.runs, self.S, self.D, self.common, self.rough, strict=True):
            z = r.z
            F = engine.effort_curve(np.maximum(search * self.lists @ z["Wa"][a], 1))
            x = z["b"][a] + F @ z["G"][a] + S @ z["A"][a] + R @ z["U"][a]
            out.append(x[:, None] + z["own"][:, a] + D @ z["C"][a] + C[:, :, z["group"][a]] - r.drift[:, a])
        return np.array(out)


if __name__ == "__main__":
    N = Now(sys.argv[1:] or [ROOT / f"data/runs/spacetime_cp8_{k}_boot.npz" for k in range(8)])
    r = N.runs[0]
    A = len(r.names)
    X, sd = np.zeros((A, len(N.ne), 12), np.float32), np.zeros((A, len(N.ne)), np.float32)
    size = np.zeros((A, 2, len(N.runs)), np.float32)  # squares by p in the 1990s and now, by run

    def one(a):
        x = N.logits(a)
        d = x[..., LATE].mean(-1) - x[..., EARLY].mean(-1)
        X[a], sd[a] = x.mean(0), d.std(0, ddof=1)
        size[a] = [expit(x[..., k]).mean(-1).sum(-1) for k in (EARLY, LATE)]

    with ThreadPoolExecutor(5) as pool:
        list(pool.map(one, range(A)))
    np.savez(
        ROOT / "data/runs/spacetime_now.npz",
        x=X,
        sd=sd,
        size=size,
        ne=N.ne,
        species=r.names,
        sq=r.sq,
        group=r.z["group"],
    )
