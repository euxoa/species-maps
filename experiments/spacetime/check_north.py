"""Do the maps go too far north? For butterflies and macros of 100 squares or more. check_north.py [RUNS]

1. The finished maps against squares north of 720 whose list since 2015 is over 0.6 of a full one: species by species.
2. With RUNS (4 for the diary; 80 s each): hidden blocks as in check_groups.py, since 2018, north of 705, squares with over 0.2 of a full
   list. Finds per predicted at the effort there was, by distance from the third northernmost find that was not hidden, and by p on the map.
"""

import sys

import numpy as np
import polars as pl
from scipy.special import expit

from species_maps import engine
from species_maps.spacetime import data, fit, gauge
from species_maps.spacetime.maps import FILE, observers

RUNS = int(sys.argv[1]) if len(sys.argv) > 1 else 0
squares, full = data.full_lists()

z = np.load(FILE)
use = (z["group"] < 2) & (z["sq"] >= 100) & np.array(["_" not in k for k in z["species"]])
names, p = z["species"][use], expit(z["x"][use][..., 8:].astype(np.float32)).mean(2)
d = data.observations().filter(pl.col("year") >= 2015).select("species", "grp", "n", "e").unique()
night = data.shares().filter(pl.col("component") == "c1")
count = d.join(night, on="grp").group_by("n", "e").agg(pl.col("share").sum())
where = pl.DataFrame({"n": squares[:, 0], "e": squares[:, 1]}).cast({k: d[k].dtype for k in "ne"})
count = where.join(count, on=["n", "e"], how="left", maintain_order="left")["share"].fill_null(0).to_numpy()
good = np.flatnonzero((squares[:, 0] >= 720) & (count > 0.6 * full[:, 0]))
found = np.zeros((len(names), len(good)), bool)
a, s = {k: i for i, k in enumerate(names)}, {tuple(squares[k]): i for i, k in enumerate(good)}
for name, _, n, e in d.iter_rows():
    if name in a and (n, e) in s:
        found[a[name], s[n, e]] = True
p = p[:, good]
expected, seen = p.sum(1), found.sum(1)
score = np.where(expected > 2, (seen - expected) / np.sqrt((p * (1 - p)).sum(1)), 0)
print(
    f"{len(good)} squares, {(expected > 2).sum()} species: expected {expected.sum():.0f}, found {seen.sum()}"
)
print(
    "found per expected, by species:", np.quantile((seen / expected)[expected > 2], [0.1, 0.5, 0.9]).round(2)
)
for i in [*np.argsort(score)[:15], *(a[k] for k in ("Nycteola degenerana", "Eilema lutarella"))]:
    print(f"  {names[i]:28s} expected {expected[i]:4.1f} found {seen[i]:2d}")
if not RUNS:
    sys.exit()

loaded = data.load()
sq, sp, u, Y, Es, Wa = loaded
T = fit.tensors(loaded)
masks = fit.hidden(sq, T, "blocks", 12)
b, group = data.blocks(sq), T["group"].cpu().numpy()
ne, us, ut = sq.select("n", "e").to_numpy(), u["s"].to_numpy(), u["t"].to_numpy()
at = {tuple(k): i for i, k in enumerate(squares)}
lists = np.array([full[at[tuple(k)]] if tuple(k) in at else [np.inf] * 3 for k in ne])[us]
unit = np.flatnonzero((ne[us, 0] >= 705) & (ut >= 9) & ((Es / lists)[:, :2].max(1) > 0.2))
s, t, y, H = us[unit], ut[unit], Y[unit].astype(float), masks[0].cpu().numpy()
E = Es[unit] @ Wa.T - y * (Wa**2).sum(1)
curve = lambda x: engine.effort_curve(np.maximum(x, 1e-3).ravel()).reshape(*x.shape, 3)
F, F1 = curve(E), curve(lists[unit] @ Wa.T)


def predicted(m):
    """Logits at the effort there was, and as on the map: a full list, no drift, observers near by."""
    z = fit.result(T, m, Wa, sq, sp, u)
    x = z["b"] + z["S"][s] @ z["A"].T + z["own"][t] + z["D"][s, t] @ z["C"].T + z["common"][s, t][:, group]
    drift = z["drift"][s, t][:, group] * gauge.effort_slope(z)
    k, inverse = np.unique(s, return_inverse=True)
    effort = lambda F: np.einsum("iak,ak->ia", F, z["G"])
    return x + effort(F) + drift + z["R"][unit] @ z["U"].T, x + effort(F1) + observers(z, ne[k])[inverse] @ z[
        "U"
    ].T


runs = [predicted(fit.train(T, masks, seed=r, weight=data.block_weights(sq, u, r))) for r in range(RUNS)]
actual, mapped = (expit(np.mean([r[k] for r in runs], 0)) for k in (0, 1))
front = np.full(len(sp), 999)
for i in range(len(sp)):
    n = np.sort(ne[np.unique(us[(Y[:, i] > 0) & ~H[:, i]]), 0])
    front[i] = n[-3] if len(n) > 2 else 999
beyond = ne[s, 0][:, None] - front
base = H[unit] & (E > 1e-6) & (group < 2) & (sp["sq"].to_numpy() >= 100)
boot = np.random.default_rng(0).integers(0, b.max() + 1, (400, b.max() + 1))


def line(name, k):
    x = np.array([np.bincount(b[s], (v * k).sum(1), b.max() + 1) for v in (y, actual)])
    top, low = x[:, boot].sum(-1)
    print(
        f"  {name:22s} seen {x[0].sum():5.0f} per predicted {x[0].sum() / x[1].sum():.2f}±{np.std(top / low):.2f}"
    )


print(f"{RUNS} runs; km from the front")
for lo, hi in ((-99, 0), (0, 3), (3, 8), (8, 15), (15, 99)):
    line(f"{lo * 10} to {hi * 10}", base & (beyond > lo) & (beyond <= hi))
print("beyond the front, by p on the map")
for lo, hi in ((0, 0.05), (0.05, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 1)):
    line(f"{lo} to {hi}", base & (beyond > 0) & (mapped > lo) & (mapped <= hi))
