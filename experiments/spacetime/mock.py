"""Proposals for the site: present state and change in one map. mock.py -> output/spacetime/mock_*.png"""

import gzip
import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from fields import ROOT
from matplotlib.collections import LineCollection
from scipy.special import expit

from species_maps import grid

OUT, GAMMA = ROOT / "output/spacetime", 0.8
Z = np.load(ROOT / "data/runs/spacetime_now.npz")
NE, NAMES = Z["ne"], {n: i for i, n in enumerate(Z["species"])}
RINGS = [r.select("e", "n").to_numpy() for r in grid.border().partition_by("ring")]
EXT = (305, 377, 660, 780)
rgb = lambda h: np.array([int(h[i : i + 2], 16) for i in (1, 3, 5)]) / 255
INK = {  # paper, middle, darkest
    "graphite": ["#fafafa", "#6c7480", "#1e242d"],
    "indigo": ["#fafafa", "#6470b0", "#1d1f5c"],
    "umber": ["#fbfaf7", "#a8763e", "#4a2a0e"],
}
GREEN, PINK = ["#fafafa", "#2f9e55", "#08512a"], rgb("#f06aa8")
OLD = ["#fafafa", "#308030", "#004000"]
plt.rcParams.update({"font.family": "Helvetica Neue", "text.color": "#191919"})


def ramp(stops, v):
    s, t = np.array([rgb(h) for h in stops]), 2 * np.clip(v, 0, 1)[:, None]
    return np.where(t < 1, s[0] + (s[1] - s[0]) * t, s[1] + (s[2] - s[1]) * (t - 1))


def state(name):
    """p in 1991-99 and 2021-26, and how sure the change is: 0 under one standard deviation, 1 over three."""
    a = NAMES[name]
    x = Z_x[a]
    old, new = x[:, :3].mean(1), x[:, 10:].mean(1)
    t = np.clip((np.abs(new - old) / Z["sd"][a] - 1) / 2, 0, 1)
    return expit(x[:, :3]).mean(1), expit(x[:, 10:]).mean(1), t * t * (3 - 2 * t)


def inks(old, new, w, ink="graphite", faint=1.0):
    """Darkness is the present p; green the part of it that is new; pink what has gone."""
    gain, loss = w * np.maximum(new - old, 0), w * np.maximum(old - new, 0)
    share = (gain / np.maximum(new, 1e-6))[:, None]
    c = (1 - share) * ramp(INK[ink], new**GAMMA) + share * ramp(GREEN, new**GAMMA)
    return c * (1 - faint * (loss**GAMMA)[:, None] * (1 - PINK))


def change(old, new, w):
    d = w * (new - old)
    up, down = (
        ramp(["#f3f3f3", "#4db06c", "#08512a"], np.maximum(d, 0) ** 0.9),
        ramp(["#f3f3f3", "#e26aa2", "#8f1255"], np.maximum(-d, 0) ** 0.9),
    )
    return np.where((d >= 0)[:, None], up, down)


def show(ax, c, ne=NE, lines=()):
    g = np.ones((120, 72, 3))
    g[ne[:, 0] - 660, ne[:, 1] - 305] = c
    ax.imshow(g, extent=EXT, origin="lower", interpolation="none")
    for v, col, style in lines:
        f = np.full((120, 72), np.nan)
        f[ne[:, 0] - 660, ne[:, 1] - 305] = v
        if np.nanmin(f) < 0.5 < np.nanmax(f):
            ax.contour(
                np.arange(305, 377) + 0.5,
                np.arange(660, 780) + 0.5,
                f,
                [0.5],
                colors=[col],
                linestyles=style,
                linewidths=1,
            )
    ax.add_collection(LineCollection(RINGS, colors="#999999", linewidths=0.4))
    ax.set(xlim=EXT[:2], ylim=(660, 779), aspect="equal")
    ax.axis("off")


def site():
    m = json.load(open(ROOT / "output/web/meta.json"))
    k = len(m["squares"])
    f = np.frombuffer(gzip.open(ROOT / "output/web/fields.gz").read(), np.uint8).reshape(-1, k)
    return (
        {s["name"]: s["field"] for s in m["species"]},
        np.cumsum(f, 1, dtype=np.uint8) / 255,
        np.array(m["squares"])[:, ::-1],
    )


def sheet(species, file):
    at, f, ne = site()
    fig, axs = plt.subplots(
        len(species),
        4,
        squeeze=False,
        figsize=(9, 3.75 * len(species)),
        gridspec_kw=dict(
            wspace=0.02, hspace=0.1, left=0.01, right=0.99, top=1 - 0.5 / (3.75 * len(species)), bottom=0.005
        ),
    )
    for row, n in zip(axs, species, strict=True):
        old, new, w = state(n)
        if at.get(n) is not None:
            show(row[0], ramp(OLD, f[at[n]] ** GAMMA), ne)
        else:
            row[0].axis("off")
        show(row[1], ramp(INK["graphite"], new**GAMMA))
        show(row[2], inks(old, new, w))
        show(row[3], change(old, new, w))
        row[0].set_title(n, style="italic", fontsize=11, loc="left", pad=3)
    for ax, t in zip(
        axs[0], ("Site now, 2000–2026", "New, 2021–26", "New + change in one", "Change alone"), strict=True
    ):
        ax.text(
            0.98,
            0.02 if False else 1.075,
            t,
            transform=ax.transAxes,
            ha="right",
            fontsize=10,
            color="#555555",
        )
    fig.savefig(OUT / file, dpi=110)
    plt.close(fig)


def colours(species, file):
    """The same species in the three candidate inks: now, and now with change."""
    fig, axs = plt.subplots(
        len(species),
        6,
        squeeze=False,
        figsize=(12.6, 3.6 * len(species)),
        gridspec_kw=dict(wspace=0.02, hspace=0.1, left=0.01, right=0.99, top=0.95, bottom=0.005),
    )
    for row, n in zip(axs, species, strict=True):
        old, new, w = state(n)
        for k, ink in enumerate(INK):
            show(row[2 * k], ramp(INK[ink], new**GAMMA))
            show(row[2 * k + 1], inks(old, new, w, ink))
        row[0].set_title(n, style="italic", fontsize=11, loc="left", pad=3)
    for k, ink in enumerate(INK):
        axs[0, 2 * k + 1].text(
            0.98, 1.03, ink, transform=axs[0, 2 * k + 1].transAxes, ha="right", fontsize=11, color="#555555"
        )
    fig.savefig(OUT / file, dpi=100)


if __name__ == "__main__":
    Z_x = Z["x"]
    a = sys.argv[1:]
    (colours if "ink" in a[0] else sheet)(a[1].split(","), a[0])
