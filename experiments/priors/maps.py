"""Fit all maps on all data with the chosen variant (ns3:LK) and write fields and fits as the package does.

The fields are drawn for a well-searched square, and effort_top.py has several opinions on what that is: each gets its
own fields_<method>.parquet, with "now" as the package has it."""

import cv
import engine as g
import folds
import numpy as np
import polars as pl
from joblib import delayed

OUT = g.ROOT / "data/runs/lepidoptera-2026-priors"


def one(Z, F, y, prior, ZG, FG, E):
    with g.threadpool_limits(1):
        r = g.fit(Z, F, y, prior)
        curve = cv.effort_terms("ns3", E) @ r["g"][:3]  # effect of effort on the logit
        return r["g"], r["w"] @ g.LOGLAM, {m: g.predict(r, ZG, f) for m, f in FG.items()}, curve


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    Z, ZG, plane, planeG = g.basis()
    whole = g.load()
    sq = pl.read_parquet(g.WORK / "sq.parquet").with_row_index("i")
    t = pl.read_parquet(g.RUN / "targets.parquet")
    seen = pl.read_parquet(g.RUN / "train.parquet").join(sq, on=g.KEYS)
    grid = pl.read_parquet(g.RUN / "grid.parquet").sort("fit", *g.KEYS)
    grid = {f[0]: d for f, d in grid.partition_by("fit", as_dict=True).items()}
    top = folds.full_lists(pl.read_parquet(g.WORK / "gridsq.parquet"))
    E = np.geomspace(1, 600, 60)
    jobs, learn_from = [], []
    for fit, species, parity in t.select("fit", "species", "parity").iter_rows():
        d = whole[species.replace(" ", "_")].select("i", "other")  # effort without the species, any year
        d = (
            d.join(seen.filter(pl.col("fit") == fit).select("i", "obs"), on="i")
            .filter(pl.col("other") > 1e-9)
            .sort("i")
        )
        y = d["obs"].to_numpy().astype(float)
        if y.sum() < 4:
            continue
        i = d["i"].to_numpy()
        F = np.column_stack([cv.effort_terms("ns3", d["other"].to_numpy()), plane[i]])
        FG = {m: np.column_stack([cv.effort_terms("ns3", v[fit]), planeG]) for m, v in top.items()}
        jobs.append((fit, Z[i], F, y, FG))
        learn_from.append(parity == "all")
    with g.pool() as par:
        on = [True] * 3 + [False] * 2
        prior, _ = g.learn([j[1:4] for j, u in zip(jobs, learn_from) if u], on, par, log=print)
        res = par(delayed(one)(z, F, y, prior, ZG, FG, E) for _, z, F, y, FG in jobs)
    for m in top:
        fields = pl.concat(
            grid[j[0]].select("fit", *g.KEYS).with_columns(p=pl.Series(r[2][m]))
            for j, r in zip(jobs, res, strict=True)
        )
        fields.write_parquet(OUT / f"fields_{m}.parquet")
    pl.DataFrame(
        [
            {"fit": j[0], "n_obs": int(j[3].sum()), "log_lambda": r[1], "curve": r[3].tolist()}
            for j, r in zip(jobs, res)
        ]
    ).write_parquet(OUT / "fits.parquet")
