"""Input of the model: which species have been seen in each square and period of three years, and how well it was searched.

The records of the monitoring schemes are taken out: they have rows of their own (schemes.py).
"""

import tomllib
from pathlib import Path

import numpy as np
import polars as pl

from .. import effort, grid, sources
from ..paths import RUNS
from . import schemes

DIR = RUNS / "spacetime"
Y0, STEP, PERIODS = 1991, 3, 12  # first year, years in a period, periods: to 2026
FULL = 2000  # effort components and full lists are from the years since this
TOPICS = 3
KNOWN = tomllib.loads((Path(__file__).parent / "species.toml").read_text())
MERGE = KNOWN["merge"]
LEAST = 4  # squares; a species with fewer is not modelled


def observations() -> pl.DataFrame:
    return sources.load("laji_latest")


def prepare() -> None:
    """Shares of the families in the effort components, and full lists of species for every square of the maps."""
    DIR.mkdir(parents=True, exist_ok=True)
    d = observations()
    recent = d.filter(pl.col("year") >= FULL)
    share = effort.shares(recent, "topics", TOPICS, {})
    share.write_parquet(DIR / "shares.parquet")
    squares = grid.prediction_squares(d.filter(pl.col("year") >= Y0))
    effort.full_lists(recent, share, {}, squares).write_parquet(DIR / "lists.parquet")


def shares() -> pl.DataFrame:
    return pl.read_parquet(DIR / "shares.parquet")


def full_lists() -> tuple[np.ndarray, np.ndarray]:
    """The squares of the maps, and the effort of a full list in each, by component."""
    t = (
        pl.read_parquet(DIR / "lists.parquet")
        .pivot("component", index=["n", "e"], values="expected")
        .sort("n", "e")
    )
    return t.select("n", "e").to_numpy(), t.select(sorted(t.columns[2:])).to_numpy()


def load(change=None):
    """Squares (s), species (a), units u = square-periods, Y units x species, effort of units by component, shares of
    species by component. change: a function that spoils the records on purpose, for tests: (records, shares) -> records."""
    d = observations().filter(pl.col("year") >= Y0)
    d = d.with_columns(pl.col("species").replace(MERGE), t=(pl.col("year") - Y0) // STEP)
    share = shares()
    comp = sorted(share["component"].unique())
    W = share.pivot("component", index="grp", values="share")
    sp = (
        d.group_by("species", "grp")
        .agg(sq=pl.struct("n", "e").n_unique())
        .filter(pl.col("sq") >= LEAST)
        .sort("species")
    )
    sq = d.select("n", "e").unique().sort("n", "e").with_row_index("s")
    d = schemes.without(d, MERGE)
    if change:
        d = change(d, share)
    u = d.select("n", "e", "t").unique().sort("n", "e", "t")
    u = u.join(sq, on=["n", "e"], maintain_order="left").with_row_index("u")
    seen = d.select("species", "grp", "n", "e", "t").unique().join(u, on=["n", "e", "t"])
    x = seen.join(sp.with_row_index("a").select("species", "a"), on="species")
    Y = np.zeros((len(u), len(sp)), np.uint8)
    Y[x["u"].to_numpy(), x["a"].to_numpy()] = 1
    count = seen.join(share, on="grp").group_by("u", "component").agg(pl.col("share").sum())
    count = count.pivot("component", index="u", values="share")
    E = u.join(count, on="u", how="left", maintain_order="left").select(comp).fill_null(0).to_numpy()
    Wa = sp.join(W, on="grp", how="left", maintain_order="left").select(comp).to_numpy()
    keep = Y.sum(1) >= 2  # one species alone says nothing about effort
    return sq, sp, u.filter(pl.Series(keep)), Y[keep], E[keep].astype(np.float32), Wa.astype(np.float32)


def blocks(sq) -> np.ndarray:
    """Number of the 50 km block of each square."""
    b = sq.select(pl.struct(pl.col("n") // 5, pl.col("e") // 5).rank("dense") - 1).to_series()
    return b.to_numpy().astype(np.int64)


def block_weights(sq, u, seed) -> np.ndarray:
    """Bayesian bootstrap: a random weight for each 50 km block, by square; the mean over units is 1."""
    b = blocks(sq)
    w = np.random.default_rng(100 + seed).exponential(size=b.max() + 1)[b]
    return w / w[u["s"].to_numpy()].mean()
