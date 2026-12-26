"""Are the maps of change as sure as they claim, group by group? check_groups.py [RUNS]

As "seen" of check_change.py: a fifth of the species is hidden in each 50 km block, and in squares searched well both before
2003 and after 2017, change seen beyond changed effort is compared with change predicted. Here by group, and for the cells
whose predicted change is over twice its standard deviation between fits with random block weights, as on the maps.
"""

import sys

import numpy as np
import torch

from species_maps.spacetime import data, fit, schemes

RUNS, WELL = int(sys.argv[1]) if len(sys.argv) > 1 else 4, 40
loaded = data.load()
sq, sp, u, Y, Es, Wa = loaded
T = fit.tensors(loaded)
masks = fit.hidden(sq, T, "blocks", 12)
H, b = masks[0].cpu().numpy(), data.blocks(sq)
n, s, t = Y.sum(1), u["s"].to_numpy(), u["t"].to_numpy()


def best(when):
    i = np.flatnonzero(when & (n >= WELL))
    i = i[np.argsort(n[i])]
    return dict(zip(s[i], i, strict=True))


early, late = best(t <= 3), best(t >= 9)
both = sorted(set(early) & set(late))
i0, i1 = np.array([early[k] for k in both]), np.array([late[k] for k in both])
use = H[i0] & (sp["sq"].to_numpy() >= 30)
row, a = np.nonzero(use)
dy = (Y[i1].astype(int) - Y[i0])[use]


@torch.no_grad()
def predicted(m):
    p = []
    for i in (i0, i1):
        i = torch.tensor(i, device=fit.dev)
        _, F, _ = fit.batch(T, i)
        X = m.parts(i, T["s"][i], T["t"][i], F)
        p += [torch.sigmoid(sum(X)).cpu().numpy()[use], torch.sigmoid(sum(X[:6])).cpu().numpy()[use]]
    return (p[2] - p[0]) - (p[3] - p[1]), p[3] - p[1]


R = [predicted(fit.train(T, masks, seed=r, weight=data.block_weights(sq, u, r))) for r in range(RUNS)]
add, still = np.array([x[0] for x in R]), np.mean([x[1] for x in R], 0)
mean, sd, left = add.mean(0), add.std(0, ddof=1), dy - still
block, group = b[s[i0]][row], T["group"].cpu().numpy()[a]
boot = np.random.default_rng(1).integers(0, b.max() + 1, (500, b.max() + 1))


def slope(k):
    top, low = (np.bincount(block[k], x[k], b.max() + 1) for x in (mean * left, mean * mean))
    return f"{top.sum() / low.sum():.2f}±{np.std(top[boot].sum(1) / low[boot].sum(1)):.2f}"


print(f"{RUNS} runs, {len(both)} squares; change seen per change predicted (1 is right)")
for g, name in enumerate(schemes.GROUPS):
    k = group == g
    sure = k & (np.abs(mean) > 2 * sd)
    up, down = sure & (mean > 0), sure & (mean < 0)
    print(
        f"  {name:12s} all {slope(k)}  sure ({sure.sum() / k.sum():.0%} of cells) up {slope(up)} down {slope(down)}"
    )
