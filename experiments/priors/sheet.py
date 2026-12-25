"""Current maps, the new model, and the new model with effort_top.py's chao estimate; for species on the command line."""

import sys

import matplotlib

matplotlib.use("Agg")
import engine as g
import maps
import matplotlib.pyplot as plt
import polars as pl

from species_maps import draw
from species_maps.project import Draw

if __name__ == "__main__":
    out, fits = sys.argv[1], sys.argv[2:]
    seen = pl.read_parquet(g.RUN / "seen.parquet")
    fig, ax = plt.subplots(3, len(fits), figsize=(2.6 * len(fits), 13.8), squeeze=False)
    for r, run in enumerate((g.RUN / "fields", maps.OUT / "fields_now", maps.OUT / "fields_chao")):
        F = pl.read_parquet(f"{run}.parquet")
        for c, f in enumerate(fits):
            draw.draw_map(
                ax[r, c], F.filter(pl.col("fit") == f), seen.filter(pl.col("fit") == f), Draw(dots=[2.0, 3.3])
            )
            ax[r, c].set_title(
                f"{f.replace('_', ' ')}\n{('current', 'new model', 'new model + new expected effort')[r]}",
                fontsize=9,
            )
    fig.tight_layout()
    g.ROOT.joinpath("output/priors").mkdir(parents=True, exist_ok=True)
    fig.savefig(g.ROOT / f"output/priors/{out}.png", dpi=90)
