"""How well are squares predicted that the model has not seen? Blocks of 50 x 50 km are left out, a fifth at a time.

Compare methods by the log loss of the same squares: smaller is better, and differences of a few units per map mean
something only over many maps. Priors are learnt without the left-out squares.
"""

import numpy as np
import polars as pl

from . import engine, spline
from .project import Project

FOLDS, SIDE = 5, 5


def folds(squares: pl.DataFrame) -> np.ndarray:
    blocks = squares.select(pl.struct(pl.col("n") // SIDE, pl.col("e") // SIDE).rank("dense") - 1).to_series()
    return np.random.default_rng(1).permutation(np.arange(blocks.max() + 1) % FOLDS)[blocks]


def predictions(p: Project, cores: int, fold_list=range(FOLDS)) -> pl.DataFrame:
    """(fit, n, e, obs, p) for left-out squares, whole-year maps. Needs a fitted project."""
    maps = pl.read_parquet(p.run_dir / "targets.parquet").filter(pl.col("parity") == "all")["fit"]
    squares = pl.read_parquet(p.run_dir / "grid.parquet").select(engine.KEYS).unique().sort(engine.KEYS)
    Z, plane = spline.basis(squares)
    train = pl.read_parquet(p.run_dir / "train.parquet").filter(pl.col("fit").is_in(maps.implode()))
    train = train.join(squares.with_row_index("i"), on=engine.KEYS).sort("fit", "i")
    train = train.with_columns(fold=pl.Series(folds(squares))[train["i"]])
    out = []
    with engine.workers(Z, cores) as pool:
        for k in fold_list:
            enough = (pl.col("obs").filter(pl.col("fold") != k).sum() >= p.min_squares).over("fit")
            data = train.filter(enough).partition_by("fit")
            jobs, tests = [], []
            for d in data:
                i, far = d["i"].to_numpy(), d["fold"].to_numpy() != k
                F = engine.columns(d["effort"].to_numpy(), plane[i])
                jobs.append((i[far], F[far], d["obs"].to_numpy().astype(float)[far]))
                tests.append((i[~far], F[~far]))
            prior = engine.learn(jobs, engine.LEARNT, pool)
            fits = pool.map(engine._fit, jobs, [prior] * len(jobs), chunksize=4)
            ps = pool.map(engine._predict, fits, *zip(*tests, strict=True), chunksize=4)
            out += [
                d.filter(pl.col("fold") == k).select("fit", *engine.KEYS, "obs", p=pl.Series(q))
                for d, q in zip(data, ps, strict=True)
            ]
    return pl.concat(out)


def loss(d: pl.DataFrame) -> pl.DataFrame:
    """Log loss per map: (fit, n_obs, loss)."""
    p = pl.col("p").clip(1e-6, 1 - 1e-6)
    each = -pl.when(pl.col("obs") > 0).then(p.log()).otherwise((1 - p).log())
    return d.group_by("fit").agg(n_obs=pl.col("obs").sum(), loss=each.sum()).sort("fit")


def by_size(losses: pl.DataFrame) -> pl.DataFrame:
    """Mean of all loss columns by how common the species is."""
    size = pl.col("n_obs").bin_intervals(
        [15, 50, 150, 500], labels=["<=15", "16-50", "51-150", "151-500", ">500"]
    )
    return (
        losses.group_by(squares=size)
        .agg(pl.len().alias("maps"), pl.col("^loss.*$").mean().round(2))
        .sort("squares")
    )
