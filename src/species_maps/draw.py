"""Draw maps: the field as shaded squares, unexpected observations as dots."""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle

from . import grid, model
from .project import Draw, Project

GREENS = LinearSegmentedColormap.from_list("greens", ["#fafafa", "#308030", "#004000"])
DOT = "#00a000"
GAMMA = 0.8  # shade = p ** GAMMA
SURPRISING_P = 0.2  # observations where the field is below this get a dot...
MAX_DOTS = 12  # ...but only this many, the most surprising first
EXTENT = (305, 376, 660, 779)  # e0, e1, n0, n1


def dots(field: pl.DataFrame | None, seen: pl.DataFrame) -> pl.DataFrame:
    """Observed squares to be drawn as dots. Without a field, all of them."""
    if field is None:
        return seen
    return (
        seen.join(field, on=["n", "e"]).filter(pl.col("p") < SURPRISING_P).sort("p", "n", "e").head(MAX_DOTS)
    )


def draw_map(ax, field: pl.DataFrame | None, seen: pl.DataFrame, style: Draw) -> None:
    e0, e1, n0, n1 = EXTENT
    if field is not None:
        z = np.full((n1 - n0, e1 - e0), np.nan)
        z[field["n"].to_numpy() - n0, field["e"].to_numpy() - e0] = field["p"].to_numpy()
        ax.imshow(z**GAMMA, extent=EXTENT, origin="lower", cmap=GREENS, vmin=0, vmax=1, interpolation="none")
        if style.contours and np.nanmin(z) < 0.1 < np.nanmax(z):
            levels = np.linspace(np.nanmin(z), np.nanmax(z), 4)[1:-1]
            ax.contour(
                np.arange(e0, e1) + 0.5, np.arange(n0, n1) + 0.5, z, levels, colors="black", linewidths=0.8
            )
    if style.grid:
        sq = grid.squares().select(pl.col("n") // 10 * 10, pl.col("e") // 10 * 10).unique()
        box = [[(e, n), (e + 10, n), (e + 10, n + 10), (e, n + 10), (e, n)] for n, e in sq.iter_rows()]
        ax.add_collection(LineCollection(box, colors="black", linewidths=0.6, alpha=0.1))
    if style.border:
        rings = [r.select("e", "n").to_numpy() for r in grid.border().partition_by("ring")]
        ax.add_collection(LineCollection(rings, colors=style.border, linewidths=style.border_width))
    size = style.dots[1 if field is None else 0]
    circles = [
        Circle((e + 0.5, n + 0.5), size / 2) for n, e in dots(field, seen).select("n", "e").iter_rows()
    ]
    ax.add_collection(PatchCollection(circles, facecolors=DOT, edgecolors="none"))
    margin = (6, 5, 1, 2) if style.grid else (0, 0, 0, 0)  # room for whole 100 km squares
    ax.set(xlim=(e0 - margin[0], e1 + margin[1]), ylim=(n0 - margin[2], n1 + margin[3]), aspect="equal")
    ax.axis("off")


def _save(args) -> Path:
    path, field, seen, style = args
    fig = plt.figure(figsize=(4.26, 7.14))
    draw_map(fig.add_axes((0, 0, 1, 1)), field, seen, style)
    for ext in style.formats:
        fig.savefig(path.with_suffix(f".{ext}"), dpi=200)
    plt.close(fig)
    return path


def draw(p: Project) -> int:
    """Draw every map of a project into output/<project>/. Returns their number."""
    p.map_dir.mkdir(parents=True, exist_ok=True)
    field = {k[0]: v for k, v in model.fields(p).partition_by("fit", as_dict=True).items()}
    seen = pl.read_parquet(p.run_dir / "seen.parquet").partition_by("fit", as_dict=True)
    jobs = [(p.map_dir / f"{k[0]}.x", field.get(k[0]), v, p.draw) for k, v in seen.items()]
    with ProcessPoolExecutor() as pool:
        return len(list(pool.map(_save, jobs, chunksize=8)))
