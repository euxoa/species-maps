"""Draw the maps of change: draw_change.py -> output/spacetime/{change_atlas.pdf, fronts.png, change_sum.png}

uv run --with pypdf python draw_change.py
"""

from concurrent.futures import ProcessPoolExecutor

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from fields import ROOT
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from pypdf import PdfWriter

from species_maps import grid

OUT = ROOT / "output/spacetime"
Z = np.load(ROOT / "data/runs/spacetime_change.npz")
NE, NAMES = Z["ne"], Z["species"]
GAIN = LinearSegmentedColormap.from_list("g", ["#8f1255", "#e26aa2", "#f3f3f3", "#4db06c", "#08512a"])
RINGS = [r.select("e", "n").to_numpy() for r in grid.border().partition_by("ring")]
EXT = (305, 377, 660, 780)
plt.rcParams.update({"font.family": "Helvetica Neue", "text.color": "#191919", "font.size": 8})
_big = {}


def big():
    """The arrays, read once per process."""
    if not _big:
        _big.update(mean=Z["mean"].astype(np.float32), sd=Z["sd"])
    return _big["mean"], _big["sd"]


def raster(v):
    g = np.full((120, 72), np.nan)
    g[NE[:, 0] - 660, NE[:, 1] - 305] = v
    return g


def land(ax):
    ax.add_collection(LineCollection(RINGS, colors="#888888", linewidths=0.3, rasterized=True))
    ax.set(xlim=EXT[:2], ylim=(660, 779), aspect="equal")
    ax.axis("off")


def line(ax, v, color, style="-", lw=1.0):
    g = raster(v)
    if np.nanmin(g) < 0.5 < np.nanmax(g):
        x, y = np.arange(305, 377) + 0.5, np.arange(660, 780) + 0.5
        ax.contour(x, y, g, [0.5], colors=[color], linewidths=lw, linestyles=style)


def sureness(d, sd):
    """0 for changes under one standard deviation, 1 over three, smoothly between: a cut would draw a line of its own."""
    t = np.clip((np.abs(d) / np.maximum(sd, 1e-6) - 1) / 2, 0, 1)
    return t * t * (3 - 2 * t)


def change_map(ax, k):
    mean, sd = big()
    old, new = mean[k][:, :3].mean(1), mean[k][:, 10:].mean(1)
    d = new - old
    rgba = GAIN((raster(d * sureness(d, sd[k])) + 1) / 2)
    rgba[np.isnan(raster(d))] = 1
    ax.imshow(rgba, extent=EXT, origin="lower", interpolation="none")
    line(ax, old, "#777777", ":", 0.9)
    line(ax, new, "#111111", "-", 0.9)
    land(ax)


def page(job):
    title, items = job
    fig, axs = plt.subplots(
        4,
        6,
        figsize=(11.7, 15),
        gridspec_kw={
            "wspace": 0.02,
            "hspace": 0.13,
            "left": 0.03,
            "right": 0.97,
            "top": 0.92,
            "bottom": 0.04,
        },
    )
    for ax in axs.flat[len(items) :]:
        ax.axis("off")
    for ax, (k, row) in zip(axs.flat, items, strict=False):
        change_map(ax, k)
        v = "" if row["recent"] is None else f"\nfront {row['recent']:+.1f} ± {row['recent_sd']:.1f} km/y"
        ax.set_title(f"{row['species']}\n\n", fontsize=8.5, style="italic", loc="left", pad=2)
        ax.text(
            0,
            1.005,
            f"{row['early']:.0f} to {row['late']:.0f} squares{v}",
            fontsize=6.3,
            color="#666666",
            transform=ax.transAxes,
        )
    fig.suptitle(title, x=0.03, y=0.975, ha="left", fontsize=11)
    fig.text(0.03, 0.018, "Change in the probability of a record at equal search, 1991–99 to 2021–26: green gained, pink lost, fading where uncertain. "
             "Lines: probability one half, dotted then, solid now. Front speed for 2006–26.", fontsize=8, color="#666666")  # fmt: skip
    f = OUT / f"_page{items[0][0]}.pdf"
    fig.savefig(f, dpi=200)
    plt.close(fig)
    return f


def atlas(t):
    ix = {n: i for i, n in enumerate(NAMES)}
    rows = [(ix[r["species"]], r) for r in t.sort("order", "species").iter_rows(named=True)]
    jobs, marks = [], set()
    for i in range(0, len(rows), 24):
        part = rows[i : i + 24]
        fams = list(dict.fromkeys(r["family"] or "?" for _, r in part))
        jobs.append((" – ".join(dict.fromkeys([fams[0], fams[-1]])), part))
    with ProcessPoolExecutor(6) as pool:
        files = list(pool.map(page, jobs))
    pdf = PdfWriter()  # text can be searched, and each family has a bookmark
    for f, (_, part) in zip(files, jobs, strict=True):
        n = len(pdf.pages)
        pdf.append(f, import_outline=False)
        for fam in dict.fromkeys(r["family"] or "?" for _, r in part):
            if fam not in marks:
                marks.add(fam)
                pdf.add_outline_item(title=fam, page_number=n)
        f.unlink()
    pdf.compress_identical_objects()
    pdf.write(OUT / "change_atlas.pdf")
    print(len(files), "pages,", len(rows), "species")


def front_lines(t, n=12):
    """Species with the clearest fronts, as lines through the periods."""
    mean, _ = big()
    ix = {x: i for i, x in enumerate(NAMES)}
    s = t.filter(
        pl.col("recent") > 3 * pl.col("recent_sd"),
        pl.col("late").is_between(500, 3000),
        pl.col("squares") >= 200,
    )
    s = s.with_columns(won=pl.col("late") - pl.col("early")).sort("won", descending=True).head(n)
    shades = ["#a9dcb8", "#74c48b", "#3fa661", "#1a7a40", "#08512a"]
    when = [
        (slice(0, 3), "1991–99"),
        (slice(4, 6), "2003–08"),
        (slice(6, 8), "2009–14"),
        (slice(8, 10), "2015–20"),
        (slice(10, 12), "2021–26"),
    ]
    fig, axs = plt.subplots(2, n // 2, figsize=(12, 7.6), gridspec_kw={"wspace": 0.02, "hspace": 0.14})
    for ax, r in zip(axs.flat, s.iter_rows(named=True), strict=True):
        land(ax)
        for c, (p, _) in zip(shades, when, strict=True):
            line(ax, mean[ix[r["species"]]][:, p].mean(1), c, lw=1.6)
        ax.set_title(f"{r['species']}\n", style="italic", fontsize=9, loc="left", pad=2)
        ax.text(
            0,
            1.01,
            f"{r['recent']:+.1f} ± {r['recent_sd']:.1f} km a year",
            fontsize=7.5,
            color="#666666",
            transform=ax.transAxes,
        )
    fig.legend(
        [plt.Line2D([], [], color=c, lw=2) for c in shades],
        [w for _, w in when],
        ncol=5,
        loc="lower center",
        frameon=False,
    )
    fig.suptitle(
        "Fronts: where the probability of a record is one half", x=0.125, y=0.97, ha="left", fontsize=12
    )
    fig.savefig(OUT / "fronts.png", dpi=150, bbox_inches="tight")


def sums():
    mean, sd = big()
    d = mean[:, :, 10:].mean(2) - mean[:, :, :3].mean(2)
    sure = np.abs(d) > 2 * sd
    up, down = (d.clip(0) * sure).sum(0), (-d.clip(None, 0) * sure).sum(0)
    fig, axs = plt.subplots(1, 3, figsize=(9.5, 5.4), gridspec_kw={"wspace": 0.02})
    top = np.quantile(np.r_[up, down], 0.99)
    seq = lambda h: LinearSegmentedColormap.from_list("s", ["#f7f7f7", *h])
    for ax, v, c, lo, title in (
        (axs[0], up, seq(["#8fd0a3", "#2f9e55", "#08512a"]), 0, "Species gained"),
        (axs[1], down, seq(["#f2b3d0", "#e26aa2", "#8f1255"]), 0, "Species lost"),
        (axs[2], up - down, GAIN, -top, "Net"),
    ):
        im = ax.imshow(raster(v), extent=EXT, origin="lower", cmap=c, vmin=lo, vmax=top, interpolation="none")
        land(ax)
        ax.set_title(title, fontsize=10, loc="left")
        fig.colorbar(im, ax=ax, shrink=0.45, pad=0.01)
    fig.suptitle(
        f"Expected change in the species list of a square, 1991–99 to 2021–26 ({len(d)} species, certain changes only)",
        x=0.125,
        ha="left",
        fontsize=11,
    )
    fig.savefig(OUT / "change_sum.png", dpi=150, bbox_inches="tight")
    n = NE[:, 0]
    for lo, hi in ((660, 680), (680, 700), (700, 720), (720, 740), (740, 780)):
        m = (n >= lo) & (n < hi)
        print(f"  northing {lo * 10}-{hi * 10} km: gained {up[m].mean():.0f}, lost {down[m].mean():.0f}")


if __name__ == "__main__":
    t = pl.read_csv(OUT / "change.csv")
    sums()
    front_lines(t)
    atlas(t)
