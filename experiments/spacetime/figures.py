"""Pictures of a fitted cp model: figures.py RUN.npz  ->  output/spacetime/*.png, and a few tables."""

import sys
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from scipy.special import expit

import gauge
from species_maps import engine, grid

ROOT = Path(__file__).parents[2]
OUT = ROOT / "output/spacetime"
OUT.mkdir(exist_ok=True, parents=True)
z = dict(np.load(sys.argv[1]))
names = z["species"]
ne = z["ne"]
P = z["ct"].shape[0]
YEARS = 1991 + 3 * np.arange(P) + 1
DIV = LinearSegmentedColormap.from_list("d", ["#0f4a96", "#338ced", "#efefef", "#eb6263", "#a01f22"])
SEQ = LinearSegmentedColormap.from_list("s", ["#f7f7f7", "#84b9f3", "#257de0", "#0e3d7e"])
plt.rcParams.update(
    {
        "font.family": "Helvetica Neue",
        "text.color": "#191919",
        "axes.edgecolor": "#cccccc",
        "xtick.color": "#666666",
        "ytick.color": "#666666",
        "font.size": 8,
    }
)
RINGS = [r.select("e", "n").to_numpy() for r in grid.border().partition_by("ring")]


def show(ax, v, cmap, lo, hi):
    g = np.full((120, 72), np.nan)
    g[ne[:, 0] - 660, ne[:, 1] - 305] = v
    im = ax.imshow(
        g, extent=(305, 377, 660, 780), origin="lower", cmap=cmap, vmin=lo, vmax=hi, interpolation="none"
    )
    ax.add_collection(LineCollection(RINGS, colors="#777777", linewidths=0.4))
    ax.set(xlim=(305, 377), ylim=(660, 779))
    ax.axis("off")
    return im


def rng(v):
    return np.sqrt((v**2).mean())


def nice(i):
    return names[i]


# --- change patterns: scale maps and curves to rms 1, let the curve rise, order by weight
S, Tt, C = z["cs"].copy(), z["ct"].copy(), z["C"].copy()
common = z["sq"] >= 50
for j in range(S.shape[1]):
    a, b = rng(S[:, j]), rng(Tt[:, j])
    sg = np.sign(Tt[-3:, j].mean() - Tt[:3, j].mean()) or 1
    S[:, j] /= a
    Tt[:, j] *= sg / b
    C[:, j] *= a * b * sg
    if S[:, j].mean() < 0 and abs(S[:, j].mean()) > 0.5:
        S[:, j] *= -1
        C[:, j] *= -1
w = np.sqrt((C[common] ** 2).mean(0))
order = np.argsort(-w)
S, Tt, C, w = S[:, order], Tt[:, order], C[:, order], w[order]
J = S.shape[1]
fig, axs = plt.subplots(
    3, J, figsize=(1.75 * J, 7.6), gridspec_kw=dict(height_ratios=[3, 1.1, 1.8], hspace=0.12, wspace=0.12)
)
for j in range(J):
    im = show(axs[0, j], S[:, j], DIV, -2.5, 2.5)
    axs[0, j].set_title(f"{j + 1}   weight {w[j]:.2f}", fontsize=9)
    ax = axs[1, j]
    ax.axhline(0, color="#cccccc", lw=0.8)
    ax.plot(YEARS, Tt[:, j], color="#257de0", lw=2)
    ax.set_ylim(-2.6, 2.6)
    ax.set_xticks([1995, 2010, 2025])
    ax.set_yticks([])
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax = axs[2, j]
    ax.axis("off")
    idx = np.flatnonzero(common)
    o = idx[np.argsort(C[idx, j])]
    ax.text(
        0,
        1,
        "with it\n"
        + "\n".join(nice(i) for i in o[::-1][:6])
        + "\n\nagainst it\n"
        + "\n".join(nice(i) for i in o[:6]),
        va="top",
        fontsize=6.3,
        linespacing=1.25,
        transform=ax.transAxes,
    )
fig.suptitle(
    "Change patterns: map × curve over time × species. Red areas follow the curve, blue areas its mirror image",
    x=0.12,
    ha="left",
    fontsize=11,
)
fig.savefig(OUT / "change_patterns.png", dpi=170, bbox_inches="tight")
plt.close()

# --- static patterns: principal axes of the smooth part over species
u_, s_, vt = np.linalg.svd((z["S"] - z["S"].mean(0)) @ z["A"][common].T, full_matrices=False)
fig, axs = plt.subplots(
    2, 6, figsize=(11, 6.6), gridspec_kw=dict(height_ratios=[3, 1.5], hspace=0.05, wspace=0.1)
)
sp_c = names[common]
share = s_**2 / (s_**2).sum()
for j in range(6):
    sg = np.sign(np.corrcoef(u_[:, j], ne[:, 0])[0, 1])
    v = u_[:, j] * sg
    show(axs[0, j], v / rng(v), DIV, -2.5, 2.5)
    axs[0, j].set_title(f"{j + 1}   {100 * share[j]:.0f}% of the variation", fontsize=9)
    r = np.corrcoef  # species whose surface is most like the pattern
    o = np.argsort(vt[j] * sg)
    axs[1, j].axis("off")
    axs[1, j].text(
        0,
        1,
        "red\n" + "\n".join(sp_c[i] for i in o[::-1][:5]) + "\n\nblue\n" + "\n".join(sp_c[i] for i in o[:5]),
        va="top",
        fontsize=6.8,
        transform=axs[1, j].transAxes,
    )
fig.suptitle("Where species live: main axes of the smooth static part", x=0.12, ha="left", fontsize=11)
fig.savefig(OUT / "static_patterns.png", dpi=170, bbox_inches="tight")
plt.close()

# --- probabilities with the same good search everywhere and in every period
share_ = pl.read_parquet(ROOT / "data/runs/lepidoptera-2026/effort_grid.parquet").pivot(
    "component", index=["n", "e"], values="expected"
)
Estar = (
    pl.DataFrame(ne, schema=["n", "e"])
    .with_columns(pl.all().cast(pl.Int32))
    .join(share_, on=["n", "e"], how="left", maintain_order="left")
    .select("c1", "c2", "c3")
    .to_numpy()
)
X = np.column_stack([np.ones(len(ne)), ne / 100])
have = ~np.isnan(Estar.astype(float)).any(1)  # a plane on the log scale: extend it
Estar = np.exp(X @ np.linalg.lstsq(X[have], np.log(Estar[have].astype(float)), rcond=None)[0])
good = z["n"] > np.quantile(z["n"], 0.95)
rough = z["R"][good].mean(0)


drift = gauge.correction(z, gauge.load(sys.argv[1])[1])[0]  # of the observers: see gauge.py


def field(a):
    E = np.maximum(0.6 * Estar @ z["Wa"][a], 1)
    F = engine.effort_curve(E)
    x = z["b"][a] + F @ z["G"][a] + z["S"] @ z["A"][a] + z["U"][a] @ rough
    return expit(x[:, None] + z["own"][:, a][None] + z["D"] @ z["C"][a] - drift[:, a][None])


R = np.array([field(a).mean(0) for a in range(len(names))]) * len(ne)  # squares per period
np.savez(OUT / "ranges.npz", R=R, species=names)
known = ["Araschnia levana", "Argynnis paphia", "Apatura iris", "Apatura ilia", "Limenitis camilla"]
ix = {n: i for i, n in enumerate(names)}
lr = np.log(R[:, -2:].mean(1) / R[:, :3].mean(1))
ok = z["sq"] >= 30
pct = lambda a: 100 * (lr[ok] < lr[a]).mean()
print("\nknown spreaders: squares early, late, percentile of growth among species with 30+ squares")
for n in known:
    if n in ix:
        a = ix[n]
        print(f"  {n:22s} {R[a, :3].mean():6.0f} {R[a, -2:].mean():6.0f}   {pct(a):5.1f}")
o = np.flatnonzero(ok & (R.max(1) > 150))
o = o[np.argsort(lr[o])]
print("\nlargest growth:", [f"{names[i]} {R[i, :3].mean():.0f}>{R[i, -2:].mean():.0f}" for i in o[::-1][:25]])
print("\nlargest decline:", [f"{names[i]} {R[i, :3].mean():.0f}>{R[i, -2:].mean():.0f}" for i in o[:25]])
print("\nmedian log growth of all species", round(float(np.median(lr[ok])), 3))
pick = [n for n in known if n in ix]
per = [0, 3, 6, 9, 11]
fig, axs = plt.subplots(
    len(pick), len(per), figsize=(8, 2.6 * len(pick)), gridspec_kw=dict(wspace=0.02, hspace=0.08)
)
for r, n in enumerate(pick):
    f = field(ix[n])
    for c, p in enumerate(per):
        im = show(axs[r, c], f[:, p], SEQ, 0, 1)
        if r == 0:
            axs[r, c].set_title(f"{1991 + 3 * p}–{1993 + 3 * p}", fontsize=9)
    axs[r, 0].text(
        -0.05,
        0.5,
        n,
        rotation=90,
        va="center",
        ha="right",
        transform=axs[r, 0].transAxes,
        style="italic",
        fontsize=9,
    )
fig.colorbar(im, ax=axs, shrink=0.3, label="probability of a record in three years, well searched")
fig.savefig(OUT / "spreaders.png", dpi=150, bbox_inches="tight")
plt.close()

fam = pl.read_csv(ROOT / "static/names_lepidoptera.csv").select("name", "family").unique("name")
fam = dict(fam.iter_rows())
f = np.array([fam.get(n) or "?" for n in names])
print("\nrough factors: families with the largest mean loading, and how much of a factor stays in a square")
v = z["Rs"][z["us"]]
for k in np.argsort(-(z["U"][common] ** 2).sum(0) * (z["R"] ** 2).sum(0)):
    m = sorted(
        ((z["U"][(f == g) & common, k].mean(), g) for g in set(f) if ((f == g) & common).sum() >= 8),
        key=lambda t: t[0],
    )
    print(
        f"  {np.sqrt((z['U'][common, k] ** 2).mean() * (z['R'][:, k] ** 2).mean()):.2f}  persistent {v[:, k].var() / (v[:, k].var() + (z['R'][:, k] - v[:, k]).var()):.2f}  +",
        [f"{g} {x:.1f}" for x, g in m[::-1][:3]],
        " -",
        [f"{g} {x:.1f}" for x, g in m[:3]],
    )
