"""Is change predicted where the species was hidden? Whole 50 km blocks are hidden (all periods) for a fifth of the species
each; in squares searched well both before 2003 and after 2017 the change seen is compared with the change predicted, at
the effort that there was. check_change.py none own cp"""

import sys

import numpy as np
import polars as pl
import torch

import spacetime as st

WELL = 40  # species in the square and period

sq, sp, u, Y, Es, Wa, T = st.data()
b = u.select(pl.struct(pl.col("n") // 5, pl.col("e") // 5).rank("dense") - 1).to_series().to_numpy()
rng = np.random.default_rng(11)
H = (rng.random((b.max() + 1, 40)) < 0.2)[b][:, rng.integers(0, 40, len(sp))]
hide = torch.tensor(H, device=st.dev)

n, s, t = Y.sum(1), u["s"].to_numpy(), u["t"].to_numpy()


def best(when):
    """The best-searched unit of each square among some periods."""
    i = np.flatnonzero(when & (n >= WELL))
    i = i[np.argsort(n[i])]
    return dict(zip(s[i], i, strict=True))


early, late = best(t <= 3), best(t >= 9)
both = sorted(set(early) & set(late))
i0, i1 = np.array([early[k] for k in both]), np.array([late[k] for k in both])
use = H[i0]  # hidden in all periods, so the same for i1
dy = (Y[i1].astype(int) - Y[i0])[use]
print(
    f"{len(both)} squares, {use.sum()} hidden pairs, {np.mean(dy > 0):.1%} gained, {np.mean(dy < 0):.1%} lost",
    flush=True,
)
common = np.broadcast_to(sp["sq"].to_numpy() >= 50, use.shape)[use]

for kind in sys.argv[1:]:
    m = st.train(T, kind, hide, 20, 8, 10, 700)
    with torch.no_grad():
        p = []
        for i in (i0, i1):
            k = torch.tensor(i, device=st.dev)
            _, F, _ = st.batch(T, k)
            p.append(torch.sigmoid(m(k, T["s"][k], T["t"][k], F)).cpu().numpy()[use])
    dp = p[1] - p[0]
    print(f"{kind}: correlation of change {np.corrcoef(dp[common], dy[common])[0, 1]:.3f}", flush=True)
    if kind == "none":
        still = dp
        continue
    # most change seen is a change of effort, which the standing maps predict too: look at what the trends add to them
    add, left = (dp - still)[common], (dy - still)[common]
    slope = (add @ left) / (add @ add)
    sq_of = np.nonzero(use)[0][common]  # squares are the independent units, not pairs
    top, low = (np.bincount(b[i0][sq_of], x, b.max() + 1) for x in (add * left, add * add))
    boot = np.random.default_rng(1).integers(0, b.max() + 1, (500, b.max() + 1))
    se = np.std(top[boot].sum(1) / low[boot].sum(1))
    print(
        f"  added by trends: seen per predicted {slope:.2f} +- {se:.2f} (1 is right, 0 useless), correlation {np.corrcoef(add, left)[0, 1]:.3f}"
    )
    cut = np.digitize(add, [-0.4, -0.2, -0.1, -0.03, 0.03, 0.1, 0.2, 0.4])
    has = [c for c in range(9) if (cut == c).sum() > 30]
    print("  predicted", [round(float(add[cut == c].mean()), 2) for c in has])
    print("  seen     ", [round(float(left[cut == c].mean()), 2) for c in has])
    print("  pairs    ", [int((cut == c).sum()) for c in has], flush=True)
