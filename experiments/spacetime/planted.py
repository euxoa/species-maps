"""Does the gauge take out a drift that we planted ourselves? Needs final.py runs 0, 1, 0 all, 0 micros."""

import numpy as np

import gauge
import spacetime

RUNS = "../../data/runs/spacetime_cp8_"
z0, G0 = gauge.load(RUNS + "0.npz")
names, grp = z0["species"], gauge.groups(z0)


def both(f):
    """Slopes per decade (counts, fitted, two corrections), in the species order of run 0; nan for species lost by thinning."""
    z, G = gauge.load(RUNS + f + ".npz")
    X = gauge.trend(z)
    planted = f.partition("_")[2] or None
    _, sp, u, Y, _, _ = spacetime.load(planted)
    count = np.array([Y[u["t"].to_numpy() == t].sum(0, dtype=float) for t in range(len(X))])
    assert (sp["species"].to_numpy() == z["species"]).all()
    rows = [np.log(count + 0.5), X, X - gauge.correction(z, G)[0], X - gauge.correction(z, G, types=True)[0]]
    ix = {n: i for i, n in enumerate(z["species"])}
    out = np.full((4, len(names)), np.nan)
    at = [k for k, n in enumerate(names) if n in ix]
    out[:, at] = np.array([gauge.slopes(x) for x in rows])[:, [ix[names[k]] for k in at]]
    return out


base = both("0")
for f, label in (
    ("1", "nothing planted, other random start"),
    ("0_all", "all species"),
    ("0_micros", "micros only"),
):
    x = both(f)
    ok = (z0["sq"] >= gauge.COMMON) & np.isfinite(x[0])
    print(f"\n{label}")
    for k, name in enumerate(("counts only", "fitted", "+ level", "+ level, types")):
        d = x[k] - base[k]
        shift = "  ".join(f"{g} {np.median(d[ok & (grp == g)]):+.3f}" for g in np.unique(grp))
        print(
            f"  {name:15s} correlation {np.corrcoef(x[k][ok], base[k][ok])[0, 1]:.3f}  median shift per decade: {shift}"
        )
