"""Maps of change from the bootstrap runs: change.py RUN.npz ...  ->  data/runs/spacetime_change.npz, output/spacetime/change.csv

Change is the mean of the last two periods (2021-26) minus the mean of the first three (1991-99). It counts as certain
in a square where it is over twice its standard deviation between the runs. A front is where p crosses one half; its speed
is the area won per year divided by the length of the front: positive when the species spreads.
"""

import sys

import gauge
import numpy as np
import polars as pl
from fields import ROOT, boots

MIN = 30  # squares
EARLY, LATE = slice(0, 3), slice(10, 12)
RECENT = 5  # period 2006-08


def fronts(P, ne):
    """Squares with p > 1/2 and length of the edge between them and the rest, for square x period."""
    g = np.zeros((122, 74, P.shape[1]), np.int8)
    at = ne[:, 0] - 659, ne[:, 1] - 304
    g[at] = np.where(P > 0.5, 1, -1)
    edge = sum(
        (g.take(range(1, g.shape[k]), k) * g.take(range(g.shape[k] - 1), k) == -1).sum((0, 1)) for k in (0, 1)
    )
    return (P > 0.5).sum(0), edge * np.pi / 4  # a slanted line has more edges than length


def speed(area, length, a, b):
    """km per year between periods a and b."""
    mean = (length[a:b] + length[a + 1 : b + 1]).sum() / 2
    return 10 * (area[b] - area[a]) / (3 * mean) if mean > 8 * (b - a) else np.nan


if __name__ == "__main__":
    runs = boots(sys.argv[1:])
    r = runs[0]
    keep = np.flatnonzero(r.sq >= MIN)
    ne, K = r.ne, len(keep)
    mean, sd = np.zeros((K, len(ne), 12), np.float16), np.zeros((K, len(ne)), np.float32)
    rows = []
    fam = pl.read_csv(ROOT / "static/names_lepidoptera.csv").unique("name").select("name", "family", "order")
    fam = {x[0]: x[1:] for x in fam.iter_rows()}
    for k, a in enumerate(keep):
        P = np.array([f(a) for f in runs])
        d = P[..., LATE].mean(-1) - P[..., EARLY].mean(-1)
        mean[k], sd[k] = P.mean(0), d.std(0, ddof=1)
        sure = np.abs(d.mean(0)) > 2 * sd[k]
        F = [fronts(p, ne) for p in P]
        v = np.array([speed(*f, 0, 11) for f in F])
        w = np.array([speed(*f, RECENT, 11) for f in F])
        tot = P.sum(1)
        ratio = np.log(tot[:, LATE].mean(1) / tot[:, EARLY].mean(1))
        q = lambda x: [float(x.mean()), float(x.std(ddof=1))] if np.isfinite(x).all() else [None, None]
        gain = d.mean(0) * sure
        rows.append(
            [r.names[a], *fam.get(r.names[a], ("?", 10**6)), int(r.sq[a]), float(tot[:, EARLY].mean()), float(tot[:, LATE].mean()),
             *q(ratio), float(gain.clip(0).sum()), float(-gain.clip(None, 0).sum()), *q(v), *q(w)]
        )  # fmt: skip
    cols = [
        "species",
        "family",
        "order",
        "squares",
        "early",
        "late",
        "log_ratio",
        "log_ratio_sd",
        "gained",
        "lost",
        "front",
        "front_sd",
        "recent",
        "recent_sd",
    ]
    t = pl.DataFrame(rows, schema=cols, orient="row").with_columns(group=pl.Series(gauge.groups(r.z)[keep]))
    t = t.with_columns(pl.col(pl.Float64).round(2))
    t.write_csv(ROOT / "output/spacetime/change.csv")
    np.savez_compressed(
        ROOT / "data/runs/spacetime_change.npz", mean=mean, sd=sd, ne=ne, species=r.names[keep]
    )
    print(f"{K} species with {MIN}+ squares")
    sure = pl.col("log_ratio").abs() > 2 * pl.col("log_ratio_sd")
    print(
        t.group_by("group").agg(
            pl.len(),
            growing=(sure & (pl.col("log_ratio") > 0)).mean().round(2),
            declining=(sure & (pl.col("log_ratio") < 0)).mean().round(2),
        )
    )
    pl.Config.set_tbl_rows(40)
    fast = t.filter(pl.col("recent") > 2 * pl.col("recent_sd"), pl.col("late") > 100)
    print("spreading fronts:", len(fast), " median km/year 2006-26:", fast["recent"].median())
    back = t.filter(pl.col("recent") < -2 * pl.col("recent_sd"), pl.col("early") > 100)
    print("retreating fronts:", len(back), " median km/year 2006-26:", back["recent"].median())
    c = ["species", "squares", "early", "late", "front", "front_sd", "recent", "recent_sd"]
    print(fast.sort("recent", descending=True).select(c).head(25), back.sort("recent").select(c).head(15))
    print(
        t.filter(
            pl.col("species").is_in(
                ["Araschnia levana", "Argynnis paphia", "Apatura iris", "Apatura ilia", "Limenitis camilla"]
            )
        ).select(c)
    )
