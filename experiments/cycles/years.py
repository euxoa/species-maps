"""Finds by year against what the model expects without good and bad years -> output/cycles/years.png, for the species named."""

import sys

import cycles
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from draw import EVEN, ODD
from scipy.special import expit
from scipy.stats import gamma

from species_maps.paths import OUTPUT

cycles.start((), None, "2", cycles.TAU)
z, r = cycles.W["z"], cycles.W["r"]
at = {s: k for k, s in enumerate(z["species"])}
names = [s.replace("_", " ") for s in sys.argv[1:]]
cols = 3
fig, axs = plt.subplots(
    -(-len(names) // cols), cols, figsize=(12, 2.1 * -(-len(names) // cols)), squeeze=False, sharex=True
)
for ax, name in zip(axs.flat, names, strict=False):
    x, h, y = cycles.offsets(at[name])
    p = expit(x + h)
    f = 0.0
    for _ in range(30):  # the level: as many finds as expected in all
        q = expit(x + h + f)
        f += (y - q).sum() / (q * (1 - q)).sum()
    p = expit(x + h + f)
    seen, want = (np.bincount(r["y"], v, cycles.YEARS) for v in (y, p))
    year = cycles.Y0 + np.arange(cycles.YEARS)
    ratio, lo, hi = seen / want, gamma.ppf(0.05, seen + 0.5) / want, gamma.ppf(0.95, seen + 0.5) / want
    c = [EVEN if k % 2 == 0 else ODD for k in year]
    ax.vlines(year, lo, hi, colors=c, lw=1, alpha=0.5)
    ax.plot(year, ratio, color="#999999", lw=0.6)
    ax.scatter(year, ratio, c=c, s=14, zorder=3)
    ax.axhline(1, color="#cccccc", lw=0.6, zorder=0)
    ax.set(ylim=(0, np.quantile(hi, 0.95)))
    ax.set_title(f"{name}, {int(seen.sum())} finds", fontsize=9, style="italic", loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=7)
    print(name, "finds by year", " ".join(f"{int(k)}" for k in seen))
for ax in axs.flat[len(names) :]:
    ax.axis("off")
fig.text(
    0.01,
    0.003,
    "Finds in a year for each expected at that year's effort, 90% intervals. Blue: even years, orange: odd years",
    fontsize=8,
)
fig.tight_layout(rect=(0, 0.02, 1, 1))
fig.savefig(OUTPUT / "cycles/years.png", dpi=110)
