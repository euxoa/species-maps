"""Fit a project: observations -> occurrence fields.

Everything passes through parquet files in data/runs/<project>/, so that the engine (now mgcv,
r/gam.R) can be replaced by anything that reads train and grid and writes fields and fits.
"""

import os
import subprocess

import polars as pl

from . import effort, grid, sources
from .paths import R_SCRIPT
from .project import Project

SEA = "_sea"
KEYS = ["n", "e"]


def targets(p: Project, d: pl.DataFrame) -> pl.DataFrame:
    """One row per map: fit, species, grp, parity. Names of fits double as file names."""
    known = d.select("species", "grp").unique()
    twice = known.filter(pl.col("species").is_duplicated())["species"].unique().to_list()
    if twice:
        raise ValueError(f"species in several groups: {sorted(twice)}")
    if p.species is not None:
        if missing := sorted(set(p.species) - set(known["species"])):
            print(f"No observations, so no map: {', '.join(missing)}")
        known = known.filter(pl.col("species").is_in(p.species))
    base = pl.col("species").str.replace_all(" ", "_")
    parts = [known.with_columns(parity=pl.lit("all"), fit=base)]
    for parity, suffix in ("even", "_0"), ("odd", "_1"):
        parts.append(
            known.filter(pl.col("species").is_in(p.two_year)).with_columns(
                parity=pl.lit(parity), fit=base + suffix
            )
        )
    return pl.concat(parts).select("fit", "species", "grp", "parity").sort("fit")


def presences(d: pl.DataFrame, t: pl.DataFrame) -> pl.DataFrame:
    """Observed squares of each fit: (fit, n, e)."""
    remainder = {"even": 0, "odd": 1}
    return pl.concat(
        t.filter(pl.col("parity") == parity)
        .join(d if parity == "all" else d.filter(pl.col("year") % 2 == remainder[parity]), on="species")
        .select("fit", *KEYS)
        .unique()
        for parity in ("all", "even", "odd")
    )


def run_r(*args) -> None:
    env = os.environ | {"OPENBLAS_NUM_THREADS": "1", "VECLIB_MAXIMUM_THREADS": "1"}
    subprocess.run(["Rscript", str(R_SCRIPT), *map(str, args)], check=True, env=env)


def fit(p: Project, cores: int = 8) -> pl.DataFrame:
    """Fit all maps of a project; returns the diagnostics."""
    d = sources.load(p.obs)
    if p.years:
        d = d.filter(pl.col("year").is_between(*p.years))
    run = p.run_dir
    run.mkdir(parents=True, exist_ok=True)
    save = lambda df, name: df.write_parquet(run / f"{name}.parquet")

    t = targets(p, d)
    squares = grid.prediction_squares(d)
    share = effort.shares(d, p.effort.method, p.effort.topics, p.effort.borrow)
    seen = effort.seen(d, share, p.effort.borrow)
    save(t, "targets")
    save(squares, "squares")
    save(share, "shares")
    save(seen, "effort_seen")
    run_r("effort", run, p.effort.diversity)
    expected = pl.read_parquet(run / "effort_grid.parquet")

    mix = t.select("fit", "grp").join(share, on="grp")
    per_fit = lambda frame, value: (
        mix.join(frame, on="component")
        .group_by("fit", *KEYS)
        .agg(effort=(pl.col("share") * pl.col(value)).sum())
        .sort("fit", *KEYS)
    )
    seen_at = presences(d, t).with_columns(obs=pl.lit(1, pl.Int32))
    train = (
        per_fit(seen, "count")
        .filter(pl.col("effort") > 0)
        .join(seen_at, on=["fit", *KEYS], how="left")
        .with_columns(pl.col("obs").fill_null(0))
        .filter(~pl.col("fit").is_in([s.replace(" ", "_") for s in p.skip]))
    )
    pred = per_fit(expected, "expected").filter(pl.col("fit").is_in(train["fit"].unique().implode()))
    if p.sea != "keep":
        sea = grid.sea_squares(keep_aland=p.sea == "fade")
        cols = ["fit", *KEYS, "effort", "obs"]
        sea_train = sea.select(fit=pl.lit(SEA), n="n", e="e", effort=pl.lit(1.0), obs="sea")
        sea_grid = squares.select(fit=pl.lit(SEA), n="n", e="e", effort=pl.lit(1.0))
        train = pl.concat([train.select(cols), sea_train.select(cols)])
        pred = pl.concat([pred, sea_grid])
    save(train, "train")
    save(pred, "grid")
    save(seen_at.select("fit", *KEYS), "seen")
    run_r("occurrence", run, p.min_squares, cores)
    return pl.read_parquet(run / "fits.parquet")


def fields(p: Project) -> pl.DataFrame:
    """Fitted occurrence probabilities (fit, n, e, p), faded towards zero at sea if so asked."""
    f = pl.read_parquet(p.run_dir / "fields.parquet")
    if p.sea == "keep":
        return f
    sea = f.filter(pl.col("fit") == SEA).select(*KEYS, p_sea="p")
    return (
        f.filter(pl.col("fit") != SEA)
        .join(sea, on=KEYS)
        .select("fit", *KEYS, p=pl.col("p") * (1 - pl.col("p_sea")) ** 0.7)
    )
