"""Maps for the site and the atlas: the probability of a record with the same good search everywhere and in every period.

maps.npz: x, the logits by species, square and period, a mean over the runs; sd, that of the change of the logit between
1991-99 and 2021-26; size, the sum of p in those years by run. The numbers of change are in output/change/change.csv.
"""

from concurrent.futures import ThreadPoolExecutor

import numpy as np
import polars as pl
from scipy.special import expit
from scipy.stats import norm

from .. import engine, names
from ..paths import OUTPUT
from . import change, gauge, schemes, smooth
from .change import EARLY, LATE
from .data import DIR, KNOWN, full_lists

FILE = DIR / "maps.npz"
OUT = OUTPUT / "change"
SEARCH = 1.0  # of a complete list, in three years; the best squares get to 0.6
DOUBT = 0.15  # doublings of effort a decade: what "most species stand still" gets wrong for macros, where the traps know better
ENOUGH = 30  # squares to show change


def observers(z, ne, km10=8.0, best=0.1):
    """Observer factors of good observers around each square: mean of the best-searched tenth of the square-periods near it.

    Not of the best in the whole country, who are in the south: in the north these factors hold much of the fauna itself.
    """
    order = np.argsort(z["n"])[::-1]
    at, R = z["ne"][z["us"]].astype(np.float32)[order], z["R"][order]
    out = np.zeros((len(ne), R.shape[1]))
    for i, x in enumerate(ne.astype(np.float32)):
        k = np.exp(-0.5 * ((at - x) ** 2).sum(1) / km10**2)
        before = np.cumsum(k, dtype=float) - k
        k = np.clip(best * k.sum(dtype=float) - before, 0, k)
        out[i] = k @ R / k.sum()
    return out


class Run:
    """A fit, with the added species, and what to subtract from its logits: the gauge, and a doubt about it."""

    def __init__(self, seed, doubt, add):
        self.z, G = gauge.load(DIR / f"fit_{seed}.npz")
        z = self.z
        self.drift = gauge.correction(z, G)[0]
        level = np.array([g not in schemes.COVERED for g in schemes.GROUPS])[z["group"]]
        self.drift = self.drift + np.outer(gauge.times(len(z["own"])), doubt * np.log(2) * G[:, 0] * level)
        if add:  # all in groups where the gauge has nothing to correct
            x = np.load(DIR / f"added_{seed}.npz")
            for k in ("b", "G", "A", "U", "C", "Wa", "sq", "group", "species"):
                z[k] = np.concatenate([z[k], x[k]])
            z["own"] = np.column_stack([z["own"], x["own"]])
            self.drift = np.column_stack([self.drift, np.zeros((len(self.drift), len(x["b"])))])

    def spread(self, ne, X, Y):
        """The surfaces on the squares of the maps; X and Y carry those of the map and of change."""
        z = self.z
        self.S = X @ z["S"]
        self.D, self.common = (np.tensordot(Y, z[k], 1).astype(np.float32) for k in ("D", "common"))
        self.rough = observers(z, ne)
        return self


class Maps:
    def __init__(self, seeds, add=True):
        seeds = list(seeds)
        doubt = DOUBT * norm.ppf((np.arange(len(seeds)) + 0.5) / len(seeds))
        doubt = np.random.default_rng(0).permutation(doubt)
        self.runs = [Run(k, x, add) for k, x in zip(seeds, doubt, strict=True)]
        z = self.runs[0].z
        self.names, self.sq, self.group = z["species"], z["sq"], z["group"]
        self.ne, self.lists = full_lists()
        new, old = self.ne.astype(float), z["ne"].astype(float)
        X = smooth.extension(new, old, smooth.MAP)
        Y = smooth.extension(new, old, smooth.CHANGE, constant=True)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda r: r.spread(self.ne, X, Y), self.runs))

    def logits(self, a):
        """run x square x period, for species number a"""
        out = []
        for r in self.runs:
            z = r.z
            F = engine.effort_curve(np.maximum(SEARCH * self.lists @ z["Wa"][a], 1))
            x = z["b"][a] + F @ z["G"][a] + r.S @ z["A"][a] + r.rough @ z["U"][a]
            moving = r.D @ z["C"][a] + r.common[:, :, z["group"][a]]
            out.append(x[:, None] + z["own"][:, a] + moving - r.drift[:, a])
        return np.array(out, np.float32)


def run(seeds) -> None:
    M = Maps(seeds)
    A, S, T = len(M.names), len(M.ne), len(M.runs[0].z["own"])
    x, sd = np.zeros((A, S, T), np.float16), np.zeros((A, S), np.float32)
    size, rows = np.zeros((A, 2, len(M.runs)), np.float32), {}

    def one(a):
        l = M.logits(a)
        P = expit(l)
        d = l[..., LATE].mean(-1) - l[..., EARLY].mean(-1)
        x[a], sd[a] = l.mean(0), d.std(0, ddof=1)
        size[a] = [P[..., k].mean(-1).sum(-1) for k in (EARLY, LATE)]
        if M.sq[a] >= ENOUGH and "_" not in M.names[a] and M.names[a] not in KNOWN["since"]:
            p = P.mean(0)
            shown = (p[:, LATE].mean(1) - p[:, EARLY].mean(1)) * change.fade(d.mean(0) / sd[a])
            rows[M.names[a]] = [int(M.sq[a]), schemes.GROUPS[M.group[a]], *change.numbers(P, shown, M.ne)]

    with ThreadPoolExecutor(6) as pool:
        list(pool.map(one, range(A)))
    np.savez(FILE, x=x, sd=sd, size=size, ne=M.ne, species=M.names, sq=M.sq, group=M.group)
    OUT.mkdir(parents=True, exist_ok=True)
    taxa = pl.read_csv(names.PATH).unique("name").select("family", "order", species="name")
    t = pl.DataFrame(
        [[k, *v] for k, v in rows.items()], ["species", "squares", "group", *change.COLUMNS], orient="row"
    )
    t = t.join(taxa, on="species", how="left").with_columns(
        pl.col("family").fill_null("?"), pl.col("order").fill_null(10**6)
    )
    t = t.sort("order", "species").with_columns(pl.col(pl.Float64).round(2))
    t.write_csv(OUT / "change.csv")
    ratio = pl.col("log_ratio") / pl.col("log_ratio_sd")
    print(
        t.group_by("group")
        .agg(pl.len(), growing=(ratio > 2).sum(), declining=(ratio < -2).sum())
        .sort("group")
    )
