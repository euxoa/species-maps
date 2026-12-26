"""Maps of a fitted model: the probability of a record with the same good search everywhere and in every period."""

from pathlib import Path

import gauge
import numpy as np
import polars as pl
import schemes
from scipy.special import expit
from scipy.stats import norm

from species_maps import engine

ROOT = Path(__file__).parents[2]
SEARCH = 1.0  # of a complete list, in three years; the best squares get to 0.6
DOUBT = 0.15  # doublings of effort a decade: what "most species stand still" gets wrong for macros, where the traps know better


def full_lists(ne):
    """Expected effort of complete lists by component. It is a plane on the log scale: extend it to all squares."""
    t = pl.read_parquet(ROOT / "data/runs/lepidoptera-2026/effort_grid.parquet")
    t = (
        t.pivot("component", index=["n", "e"], values="expected")
        .select("n", "e", "c1", "c2", "c3")
        .to_numpy()
    )
    X = lambda x: np.column_stack([np.ones(len(x)), x / 100])
    return np.exp(X(ne) @ np.linalg.lstsq(X(t[:, :2]), np.log(t[:, 2:]), rcond=None)[0])


def boots(files):
    """The runs, with the doubt about the level of micros and of the searched-for spread over them."""
    files, z = list(files), norm.ppf((np.arange(len(files)) + 0.5) / len(files))
    return [Fields(f, DOUBT * x) for f, x in zip(files, np.random.default_rng(0).permutation(z), strict=True)]


def observers(z, ne, km10=8.0, best=0.9):
    """Observer factors of good observers around each square: mean of the best-searched tenth of the square-periods near it.

    Not of the best in the whole country, who are in the south: in the north these factors hold much of the fauna itself.
    """
    at, n = z["ne"][z["us"]].astype(float), z["n"]
    order = np.argsort(n)[::-1]
    at, R = at[order], z["R"][order]
    out = np.zeros((len(ne), R.shape[1]))
    for i, x in enumerate(ne.astype(float)):
        k = np.exp(-0.5 * ((at - x) ** 2).sum(1) / km10**2)
        c = np.cumsum(k)
        k = k * np.clip((1 - best) * c[-1] - (c - k), 0, k) / np.maximum(k, 1e-30)
        out[i] = k @ R / k.sum()
    return out


class Fields:
    def __init__(self, f, doubt=0.0):
        self.z, G = gauge.load(f)
        z = self.z
        self.names, self.ne, self.sq = z["species"], z["ne"], z["sq"]
        self.effort = SEARCH * full_lists(z["ne"])
        self.rough = observers(z, z["ne"])
        self.drift = gauge.correction(z, G)[0]
        level = np.array([g not in schemes.COVERED for g in schemes.GROUPS])[z["group"]]
        self.drift = self.drift + np.outer(gauge.times(len(z["own"])), doubt * np.log(2) * G[:, 0] * level)

    def common(self, a):
        return self.z["common"][:, :, self.z["group"][a]]

    def __call__(self, a):
        """Square x period, for species number a."""
        z = self.z
        F = engine.effort_curve(np.maximum(self.effort @ z["Wa"][a], 1))
        x = z["b"][a] + F @ z["G"][a] + z["S"] @ z["A"][a] + self.rough @ z["U"][a]
        return expit(
            x[:, None] + z["own"][:, a][None] + z["D"] @ z["C"][a] + self.common(a) - self.drift[:, a][None]
        )
