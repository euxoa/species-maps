"""The held-out squares: blocks of 50 x 50 km dealt into five folds."""

import engine as g
import numpy as np
import polars as pl

FOLDS, SIDE, MIN = 5, 5, 4


def setup(fold):
    """Per species: square index, held-in mask, 0/1, effort with and without its own record; and the basis."""
    Z, _, plane, _ = g.basis()
    sq = pl.read_parquet(g.WORK / "sq.parquet")
    blk = (sq["n"].to_numpy() // SIDE) * 1000 + sq["e"].to_numpy() // SIDE
    u, inv = np.unique(blk, return_inverse=True)
    f_of = np.random.default_rng(1).permutation(np.arange(len(u)) % FOLDS)[inv]
    out = []
    for f, d in g.load().items():
        d = d.filter(pl.col("other") > 1e-9)
        i, o = d["i"].to_numpy(), d["obs"].to_numpy().astype(float)
        t = f_of[i] != fold
        if o[t].sum() >= MIN:
            out.append(
                {"fit": f, "i": i, "t": t, "y": o, "own": d["effort"].to_numpy(), "E": d["other"].to_numpy()}
            )
    return Z, plane, out
