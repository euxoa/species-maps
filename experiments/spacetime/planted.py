"""Does the model take out a drift of the observers that we plant ourselves? planted.py; four fits.

Records are dropped at random, half of them in the first period and none in the last: of all species, or of micros only. The
trends should be as without that, and no more different than with another random start.
"""

import numpy as np
import polars as pl

from species_maps.spacetime import data, fit, gauge, schemes


def drop(micros):
    def f(d, share):
        first = share.sort("share", descending=True).group_by("grp", maintain_order=True).first()
        third = first.filter(pl.col("component") == "c3")["grp"]
        hit = pl.col("grp").is_in(third.implode()) if micros else pl.lit(True)
        keep = pl.Series(np.random.default_rng(5).random(len(d)))
        return d.filter(~hit | (keep > 0.5 * (1 - pl.col("t") / (data.PERIODS - 1))))

    return f


def slopes(change=None, seed=0):
    """Per decade: of log counts, as fitted, and with the level of gauge.py."""
    loaded = data.load(change)
    sq, sp, u, Y, _, Wa = loaded
    T = fit.tensors(loaded)
    z = fit.result(T, fit.train(T, seed=seed), Wa, sq, sp, u)
    G, X = gauge.effort_slope(z)[:, None], gauge.trend(z)
    count = np.array([Y[u["t"].to_numpy() == t].sum(0, dtype=float) for t in range(data.PERIODS)])
    return z, [gauge.slopes(x) for x in (np.log(count + 0.5), X, X - gauge.correction(z, G)[0])]


z, base = slopes()
group = np.array(schemes.GROUPS)[z["group"]]
ok = z["sq"] >= gauge.COMMON
for label, args in (
    ("nothing planted, other random start", (None, 1)),
    ("all species", (drop(False),)),
    ("micros only", (drop(True),)),
):
    print(f"\n{label}", flush=True)
    for name, x, y in zip(("counts only", "fitted", "+ level"), slopes(*args)[1], base, strict=True):
        shift = "  ".join(f"{g} {np.median((x - y)[ok & (group == g)]):+.3f}" for g in schemes.GROUPS)
        print(
            f"  {name:12s} correlation {np.corrcoef(x[ok], y[ok])[0, 1]:.3f}  median shift per decade: {shift}"
        )
