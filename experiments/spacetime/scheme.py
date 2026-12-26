"""Trends in the national monitoring schemes against those of the model: scheme.py nocturna|nafi FIRST LAST RUN.npz ...

Each species gets a logistic regression of being found in a place and year, on the place (ridge), log effort and time. The
effort is known: nights of trapping in Nocturna, days of observation in NAFI. The model's trend is its mean over the same
places and years. Where the scheme sees no change the model should see none: the intercept is what is left of the drift of observers.

NAFI changed from forms for a year with complete lists (to 2008) to entries for a day (from 2018): its days are not the same
effort before and after, so use 1991 to 2008 only. Nocturna traps are the same throughout, with a gap from 2020 to 2024.
"""

import sys

import gauge
import numpy as np
import polars as pl

from species_maps.paths import RAW, ROOT

MERGE = {k: v for k, v in gauge.KNOWN["merge"].items()}
PLACE = pl.format("{}:{}", *(pl.col(c).cast(pl.Float64).cast(pl.Int32) for c in ("lat", "lon")))
LEAST = {"nocturna": 60, "nafi": 5}  # effort of a place and year


def places(name, first, last):
    """Place-years with enough effort, in places with at least five of them that span ten years or more."""
    v = (
        pl.read_parquet(RAW / f"monitoring/{name}_visits.parquet")
        .filter(pl.col("lat") != "")
        .unique("gatheringId")
    )
    v = v.filter(pl.col("year").is_between(first, last))
    begin, end = (pl.col(c).str.slice(0, 10).str.to_date(strict=False) for c in ("begin", "end"))
    v = v.with_columns(place=PLACE, begin=begin, days=(end - begin).dt.total_days())
    if name == "nocturna":
        y = v.group_by("place", "year").agg(effort=pl.col("days").clip(1, 31).sum())
    else:  # days given on the form, or else forms of one day; several observers on one day count as so many days
        f = pl.read_parquet(RAW / "monitoring/nafi_facts.parquet")
        said = f.filter(~pl.col("fact").str.contains("Census")).with_columns(
            pl.col("value").cast(pl.Float64, strict=False)
        )
        v = v.join(said.group_by("gatheringId").agg(said=pl.col("value").max()), on="gatheringId", how="left")
        v = v.with_columns(days=pl.col("said").fill_null(pl.when(pl.col("days") <= 1).then(1.0)))
        known = pl.col("days").is_not_null().mean() > 0.9
        y = (
            v.group_by("place", "year")
            .agg(effort=pl.col("days").sum(), known=known)
            .filter("known")
            .drop("known")
        )
    y = y.filter(pl.col("effort") >= LEAST[name])
    span = pl.col("year").max().over("place") - pl.col("year").min().over("place")
    return y.filter(pl.len().over("place") >= 5, span >= min(10, (last - first) * 0.6)).sort("place", "year")


def found(name, y):
    """Place-year x species: found or not."""
    d = (
        pl.read_parquet(RAW / f"monitoring/{name}.parquet")
        .filter(pl.col("lat") != "")
        .with_columns(place=PLACE, species=pl.col("speciesScientificName").replace(MERGE))
    )
    d = d.filter(pl.col("species") != "").select("place", "year", "species").unique()
    d = d.join(y.with_row_index("i").select("i", "place", "year"), on=["place", "year"])
    names = np.array(sorted(d["species"].unique()))
    out = np.zeros((len(y), len(names)))
    out[d["i"].to_numpy(), np.searchsorted(names, d["species"].to_numpy().astype(str))] = 1
    return names, out


def trends(y, Y):
    """Slope per decade of each species on the logit scale, and its standard error."""
    place = y["place"].rank("dense").to_numpy().astype(int) - 1
    t = (y["year"].to_numpy() - y["year"].mean()) / 10
    e = np.log(y["effort"].to_numpy())
    X = np.column_stack([np.ones(len(y)), t, e - e.mean(), np.eye(place.max() + 1)[place]])
    ridge = np.r_[1e-4, 0.25, 0.25, np.full(place.max() + 1, 0.15)]
    out = np.zeros((2, Y.shape[1]))
    for a in range(Y.shape[1]):
        c = np.zeros(X.shape[1])
        for _ in range(12):
            p = 1 / (1 + np.exp(-np.clip(X @ c, -15, 15)))
            H = (X.T * (p * (1 - p))) @ X + np.diag(ridge)
            c += np.clip(np.linalg.solve(H, X.T @ (Y[:, a] - p) - ridge * c), -3, 3)
        out[:, a] = c[1], np.sqrt(np.linalg.inv(H)[1, 1])
    return out


def line(x, y, w):
    """Weighted robust line y = k x + c, with standard errors from resampled species."""

    def fit(i):
        X, r, k = np.column_stack([x[i], np.ones(len(i))]), np.zeros(len(i)), None
        for _ in range(30):
            s = 1.5 * np.median(np.abs(r)) + 1e-6
            v = w[i] / (1 + (r / s) ** 2 * (r != 0))
            k = np.linalg.solve((X.T * v) @ X, (X.T * v) @ y[i])
            r = y[i] - X @ k
        return k

    rng = np.random.default_rng(0)
    return fit(np.arange(len(x))), np.std([fit(rng.integers(0, len(x), len(x))) for _ in range(200)], 0)


if __name__ == "__main__":
    name, first, last = sys.argv[1], *map(int, sys.argv[2:4])
    y = places(name, first, last)
    names, Y = found(name, y)
    print(f"{name}: {y['place'].n_unique()} places, {len(y)} place-years")
    seen = np.bincount((y["year"].to_numpy() - 1991) // 3, minlength=12)
    print(f"  {first} to {last}, place-years by period", seen)
    ok = (Y.sum(0) >= 20) & (Y.mean(0) < 0.97)
    names, Y = names[ok], Y[:, ok]
    b, se = trends(y, Y)
    fam = pl.read_csv(ROOT / "static/names_lepidoptera.csv").unique("name")
    fam = dict(zip(fam["name"], fam["family"], strict=True))
    for f in sys.argv[4:]:
        z, G = gauge.load(f)
        at = {f"{n}:{e}": i for i, (n, e) in enumerate(z["ne"])}
        here = np.zeros(len(z["ne"]), bool)
        for q in y["place"].unique():
            n, e = (int(v) // (10 if name == "nocturna" else 1) for v in q.split(":"))
            if (k := at.get(f"{n}:{e}")) is not None:
                here[k] = True
        h, q, _ = gauge.correction(z, G)
        # slope over the same periods, weighted as the scheme is
        t = gauge.times(12)
        t = t - seen @ t / seen.sum()
        m = (seen * t) @ (gauge.trend(z, here) - h) / (seen @ t**2)
        ix = {n: i for i, n in enumerate(z["species"])}
        k = np.array([i for i, n in enumerate(names) if n in ix])
        a = np.array([ix[names[i]] for i in k])
        g = gauge.groups(z)[a]
        print(
            f"  {f.split('/')[-1]}: {len(k)} species, gauge applied {q[0] / np.log(2):+.3f} doublings per decade"
        )
        for grp in ["all", *np.unique(g)]:
            u = np.flatnonzero((g == grp) | (grp == "all"))
            if len(u) < 15:
                continue
            x, v = b[k[u]], m[a[u]]
            c, e = line(x, v, 1 / (0.15**2 + se[k[u]] ** 2))
            print(
                f"    {grp:13s}{len(u):4d}  correlation {np.corrcoef(x, v)[0, 1]:.2f}  median scheme {np.median(x):+.2f}"
                f" model {np.median(v):+.2f}  model where scheme is flat {c[1]:+.3f}±{e[1]:.3f}  model per scheme {c[0]:.2f}±{e[0]:.2f}"
            )
        fm = np.array([fam.get(n) or "?" for n in names[k]])
        for ff in np.unique(fm):
            u = fm == ff
            if u.sum() >= 12:
                print(
                    f"      {ff:15s}{u.sum():4d}  median scheme {np.median(b[k[u]]):+.2f}  model {np.median(m[a[u]]):+.2f}"
                )
