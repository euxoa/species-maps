"""Maps of the likely two-year cycles -> output/cycles/maps.png: blue where even years are good, orange where odd ones are.

Darkness is the probability of a find in a good year against a bad one at equal effort, faded by the certainty of the direction and
by how much the species lives there. draw.py [least probability of a cycle]
"""

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from cycles import OUT, prepare
from matplotlib.colors import to_rgb
from rank import draws, lives, northern, weights

from species_maps.paths import OUTPUT
from species_maps.spacetime.atlas import land
from species_maps.spacetime.data import DIR

EVEN, ODD = (np.array(to_rgb(c)) for c in ("#1f5fa8", "#d9691a"))
EXT = 305, 376, 660, 779


def field(run, k, r, B, z):
    """rgb of each square"""
    d = draws(run, k, r, np.random.default_rng(0), 1000) @ B.T
    m = np.median(d, 0)
    sure = np.clip(np.abs((d > 0).mean(0) - 0.5) * 4 - 1, 0, 1)  # 0 at 75%, 1 at 100%
    strong = np.tanh(np.abs(m) / 0.8)
    live = lives(z, run["a"][k])
    a = (strong * sure * np.clip(live / 0.35, 0, 1))[:, None]
    base = 1 - 0.13 * np.clip(live / 0.35, 0, 1)[:, None]
    return base * (1 - a) + np.where(m[:, None] > 0, EVEN, ODD) * a


if __name__ == "__main__":
    least = float(sys.argv[1]) if len(sys.argv) > 1 else 0.8
    run, z, B = dict(np.load(OUT / "2_2.npz")), dict(np.load(DIR / "fit_0.npz")), prepare()[5]
    r = weights(run["ev"], northern(z, run["a"]))[1]
    t = pl.read_csv(OUTPUT / "cycles/2_2.csv").filter(pl.col("p_cycle") >= least)
    at = {s: k for k, s in enumerate(run["species"])}
    cols = 8
    rows = -(-len(t) // cols)
    fig, axs = plt.subplots(rows, cols, figsize=(1.75 * cols, 3.1 * rows), squeeze=False)
    n, e = z["ne"].T
    for ax in axs.flat:
        ax.axis("off")
    for ax, x in zip(axs.flat, t.iter_rows(named=True), strict=False):
        img = np.ones((EXT[3] - EXT[2], EXT[1] - EXT[0], 3))
        img[n - EXT[2], e - EXT[0]] = field(run, at[x["species"]], r, B, z)
        ax.imshow(img, extent=EXT, origin="lower", interpolation="none")
        land(ax)
        ax.set_title(f"{x['species']}\n{x['finds']} finds, P {x['p_cycle']:.2f}", fontsize=7, style="italic")
    fig.text(
        0.01,
        0.002,
        "Two-year cycles: blue, even years good; orange, odd years good; pale, weak or uncertain",
        fontsize=8,
    )
    fig.tight_layout()
    fig.savefig(OUTPUT / "cycles/maps.png", dpi=110)
    print(len(t), "maps")
