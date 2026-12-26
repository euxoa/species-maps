"""Maps of a fitted model: the probability of a record with the same good search everywhere and in every period."""

from pathlib import Path

import numpy as np
import polars as pl
from scipy.special import expit

import gauge
from species_maps import engine

ROOT = Path(__file__).parents[2]
SEARCH = 0.6  # of a complete list, in three years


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


class Fields:
    def __init__(self, f):
        self.z, G = gauge.load(f)
        z = self.z
        self.names, self.ne, self.sq = z["species"], z["ne"], z["sq"]
        self.effort = SEARCH * full_lists(z["ne"])
        self.rough = z["R"][z["n"] > np.quantile(z["n"], 0.95)].mean(
            0
        )  # observers of the best-searched squares
        self.drift = gauge.correction(z, G)[0]

    def common(self, a):
        return self.z["common"][:, :, self.z["group"][a]]

    def __call__(self, a):
        """Square x period, for species number a."""
        z = self.z
        F = engine.effort_curve(np.maximum(self.effort @ z["Wa"][a], 1))
        x = z["b"][a] + F @ z["G"][a] + z["S"] @ z["A"][a] + z["U"][a] @ self.rough
        return expit(
            x[:, None] + z["own"][:, a][None] + z["D"] @ z["C"][a] + self.common(a) - self.drift[:, a][None]
        )
