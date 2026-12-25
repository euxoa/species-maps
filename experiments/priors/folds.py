"""The held-out squares: blocks of 50 x 50 km dealt into five folds."""

import engine as g
import numpy as np
import polars as pl

FOLDS, SIDE, MIN = 5, 5, 4


def full_lists(squares):
    """By method of effort_top.py and species: the count a well-searched square would have, at the given squares."""
    path = g.WORK / "effort_top.parquet"
    if not path.exists():
        return {}
    top = pl.read_parquet(path)
    share = pl.read_parquet(g.RUN / "shares.parquet")
    t = pl.read_parquet(g.RUN / "targets.parquet").select("fit", "grp")
    out = {}
    for (m,), x in top.partition_by("method", as_dict=True).items():
        wide = squares.select(g.KEYS).join(
            x.pivot("component", index=g.KEYS, values="expected"),
            on=g.KEYS,
            how="left",
            maintain_order="left",
        )
        w = share.pivot("component", index="grp", values="share")
        comp = [c for c in wide.columns if c not in g.KEYS]
        W = t.join(w, on="grp", maintain_order="left").select(comp).to_numpy()
        out[m] = dict(zip(t["fit"], W @ wide.select(comp).to_numpy().T, strict=True))
    return out


def setup(fold):
    """Per species: square index, held-in mask, 0/1, effort with and without its own record; and the basis."""
    Z, _, plane, _ = g.basis()
    sq = pl.read_parquet(g.WORK / "sq.parquet")
    blk = (sq["n"].to_numpy() // SIDE) * 1000 + sq["e"].to_numpy() // SIDE
    u, inv = np.unique(blk, return_inverse=True)
    f_of = np.random.default_rng(1).permutation(np.arange(len(u)) % FOLDS)[inv]
    full = full_lists(sq)
    out = []
    for f, d in g.load().items():
        d = d.filter(pl.col("other") > 1e-9)
        i, o = d["i"].to_numpy(), d["obs"].to_numpy().astype(float)
        t = f_of[i] != fold
        if o[t].sum() >= MIN:
            out.append(
                {
                    "fit": f,
                    "i": i,
                    "t": t,
                    "y": o,
                    "own": d["effort"].to_numpy(),
                    "E": d["other"].to_numpy(),
                    "full": {m: v[f][i] for m, v in full.items()},
                }
            )
    return Z, plane, out
